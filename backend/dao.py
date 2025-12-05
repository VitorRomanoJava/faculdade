import hashlib
from typing import Any, Dict, List, Optional

import mysql.connector

from db import get_connection


def _hash_password(raw_password: str) -> str:
    return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()


def check_password(raw_password: str, hashed_password: str) -> bool:
    return _hash_password(raw_password) == hashed_password


def create_user(
    nome: str,
    email: str,
    senha: str,
    tipo_usuario: str,
    paciente_info: Optional[Dict[str, Any]] = None,
    medico_info: Optional[Dict[str, Any]] = None,
) -> int:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO usuario (nome, email, senha_hash, tipo_usuario)
                VALUES (%s, %s, %s, %s)
                """,
                (nome, email, _hash_password(senha), tipo_usuario),
            )
            user_id = cur.lastrowid

            if tipo_usuario == "PACIENTE":
                info = paciente_info or {}
                cur.execute(
                    """
                    INSERT INTO paciente (id, data_nascimento, telefone, endereco)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        user_id,
                        info.get("data_nascimento"),
                        info.get("telefone"),
                        info.get("endereco"),
                    ),
                )

            if tipo_usuario == "MEDICO":
                info = medico_info or {}
                cur.execute(
                    """
                    INSERT INTO medico (id, crm, especialidade, clinica_id)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        user_id,
                        info.get("crm"),
                        info.get("especialidade"),
                        info.get("clinica_id"),
                    ),
                )

        conn.commit()
        return user_id
    except mysql.connector.Error as exc:
        conn.rollback()
        raise exc
    finally:
        conn.close()


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(
                "SELECT id, nome, email, senha_hash, tipo_usuario FROM usuario WHERE email = %s",
                (email,),
            )
            return cur.fetchone()
    finally:
        conn.close()


def create_consulta(
    paciente_id: int,
    medico_id: int,
    clinica_id: Optional[int],
    data_consulta: str,
    hora_inicio: str,
    tipo: str,
    observacoes: Optional[str] = None,
) -> int:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM consulta
                WHERE medico_id = %s
                  AND data_consulta = %s
                  AND hora_inicio = %s
                  AND status <> 'CANCELADA'
                """,
                (medico_id, data_consulta, hora_inicio),
            )
            if cur.fetchone():
                raise ValueError("Horário já ocupado para este médico.")

            cur.execute(
                """
                INSERT INTO consulta (paciente_id, medico_id, clinica_id, data_consulta, hora_inicio, tipo, observacoes)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                        paciente_id,
                        medico_id,
                        clinica_id,
                        data_consulta,
                        hora_inicio,
                        tipo,
                        observacoes,
                ),
            )
            consulta_id = cur.lastrowid

            try:
                registrar_notificacao(
                    usuario_id=paciente_id,
                    mensagem=f"Consulta agendada para {data_consulta} às {hora_inicio}",
                    tipo_evento="CONSULTA_AGENDADA",
                )
                registrar_notificacao(
                    usuario_id=medico_id,
                    mensagem=f"Nova consulta agendada para {data_consulta} às {hora_inicio}",
                    tipo_evento="CONSULTA_AGENDADA",
                )
            except Exception:
                pass
        conn.commit()
        return consulta_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_consultas_por_usuario(user_id: int, tipo_usuario: str) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            if tipo_usuario == "PACIENTE":
                cur.execute(
                    "SELECT * FROM consulta WHERE paciente_id = %s ORDER BY data_consulta, hora_inicio",
                    (user_id,),
                )
            elif tipo_usuario == "MEDICO":
                cur.execute(
                    "SELECT * FROM consulta WHERE medico_id = %s ORDER BY data_consulta, hora_inicio",
                    (user_id,),
                )
            else:
                cur.execute("SELECT * FROM consulta ORDER BY data_consulta, hora_inicio")
            return cur.fetchall()
    finally:
        conn.close()


def cancelar_consulta(consulta_id: int) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE consulta SET status = 'CANCELADA' WHERE id = %s", (consulta_id,)
            )
            rowcount = cur.rowcount
        conn.commit()
        if rowcount > 0:
            try:
                with get_connection() as conn2:
                    with conn2.cursor(dictionary=True) as cur2:
                        cur2.execute(
                            "SELECT paciente_id, medico_id, data_consulta, hora_inicio FROM consulta WHERE id = %s",
                            (consulta_id,),
                        )
                        row = cur2.fetchone()
                        if row:
                            registrar_notificacao(
                                usuario_id=row["paciente_id"],
                                mensagem=f"Consulta cancelada de {row['data_consulta']} às {row['hora_inicio']}",
                                tipo_evento="CONSULTA_CANCELADA",
                            )
                            registrar_notificacao(
                                usuario_id=row["medico_id"],
                                mensagem=f"Consulta cancelada de {row['data_consulta']} às {row['hora_inicio']}",
                                tipo_evento="CONSULTA_CANCELADA",
                            )
            except Exception:
                pass
        return rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def criar_disponibilidade(
    medico_id: int, dia_semana: int, hora_inicio: str, hora_fim: str
) -> int:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO disponibilidade_medico (medico_id, dia_semana, hora_inicio, hora_fim)
                VALUES (%s, %s, %s, %s)
                """,
                (medico_id, dia_semana, hora_inicio, hora_fim),
            )
            disp_id = cur.lastrowid
        conn.commit()
        return disp_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listar_disponibilidade(medico_id: int) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(
                """
                SELECT * FROM disponibilidade_medico
                WHERE medico_id = %s
                ORDER BY dia_semana, hora_inicio
                """,
                (medico_id,),
            )
            return cur.fetchall()
    finally:
        conn.close()


def relatorio_consultas_por_medico(
    inicio: Optional[str] = None, fim: Optional[str] = None
) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            base = "SELECT medico_id, COUNT(*) AS total FROM consulta WHERE 1=1"
            params: List[Any] = []
            if inicio:
                base += " AND data_consulta >= %s"
                params.append(inicio)
            if fim:
                base += " AND data_consulta <= %s"
                params.append(fim)
            base += " GROUP BY medico_id"
            cur.execute(base, tuple(params))
            return cur.fetchall()
    finally:
        conn.close()


def relatorio_consultas_por_tipo(
    inicio: Optional[str] = None, fim: Optional[str] = None
) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            base = "SELECT tipo, COUNT(*) AS total FROM consulta WHERE 1=1"
            params: List[Any] = []
            if inicio:
                base += " AND data_consulta >= %s"
                params.append(inicio)
            if fim:
                base += " AND data_consulta <= %s"
                params.append(fim)
            base += " GROUP BY tipo"
            cur.execute(base, tuple(params))
            return cur.fetchall()
    finally:
        conn.close()


def registrar_notificacao(
    usuario_id: int, mensagem: str, tipo_evento: Optional[str] = None
) -> int:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO notificacao (usuario_id, mensagem, tipo_evento)
                VALUES (%s, %s, %s)
                """,
                (usuario_id, mensagem, tipo_evento),
            )
            notif_id = cur.lastrowid
        conn.commit()
        return notif_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listar_notificacoes(usuario_id: int, limite: int = 20) -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute(
                """
                SELECT id, mensagem, tipo_evento, criado_em
                FROM notificacao
                WHERE usuario_id = %s
                ORDER BY criado_em DESC
                LIMIT %s
                """,
                (usuario_id, limite),
            )
            return cur.fetchall()
    finally:
        conn.close()


def listar_usuarios() -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("SELECT id, nome, email, tipo_usuario FROM usuario ORDER BY id DESC")
            return cur.fetchall()
    finally:
        conn.close()


def listar_clinicas() -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("SELECT id, nome, endereco, telefone, email FROM clinica ORDER BY id DESC")
            return cur.fetchall()
    finally:
        conn.close()


def criar_clinica(nome: str, endereco: Optional[str], telefone: Optional[str], email: Optional[str]) -> int:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO clinica (nome, endereco, telefone, email)
                VALUES (%s, %s, %s, %s)
                """,
                (nome, endereco, telefone, email),
            )
            cid = cur.lastrowid
        conn.commit()
        return cid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def deletar_clinica(clinica_id: int) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM clinica WHERE id = %s", (clinica_id,))
            count = cur.rowcount
        conn.commit()
        return count > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
