from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

import dao

app = FastAPI(title="ClinicBook API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RegisterRequest(BaseModel):
    nome: str
    email: EmailStr
    senha: str
    tipo_usuario: str
    data_nascimento: Optional[str] = None
    telefone: Optional[str] = None
    endereco: Optional[str] = None
    crm: Optional[str] = None
    especialidade: Optional[str] = None
    clinica_id: Optional[int] = None


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str


class ConsultaCreate(BaseModel):
    paciente_id: int
    medico_id: int
    clinica_id: Optional[int] = None
    data_consulta: str
    hora_inicio: str
    tipo: str = "CLINICA"
    observacoes: Optional[str] = None


class DisponibilidadeCreate(BaseModel):
    medico_id: int
    dia_semana: int
    hora_inicio: str
    hora_fim: str


class NotificacaoCreate(BaseModel):
    usuario_id: int
    mensagem: str
    tipo_evento: Optional[str] = None


@app.get("/teste")
def healthcheck():
    return {"status": "ok"}


@app.post("/auth/register")
def registrar_usuario(payload: RegisterRequest):
    tipo = payload.tipo_usuario.upper()
    if tipo not in {"PACIENTE", "MEDICO", "ADMIN"}:
        raise HTTPException(status_code=400, detail="tipo_usuario inválido.")

    paciente_info = None
    medico_info = None
    if tipo == "PACIENTE":
        paciente_info = {
            "data_nascimento": payload.data_nascimento,
            "telefone": payload.telefone,
            "endereco": payload.endereco,
        }
    if tipo == "MEDICO":
        medico_info = {
            "crm": payload.crm,
            "especialidade": payload.especialidade,
            "clinica_id": payload.clinica_id,
        }

    try:
        user_id = dao.create_user(
            nome=payload.nome,
            email=payload.email,
            senha=payload.senha,
            tipo_usuario=tipo,
            paciente_info=paciente_info,
            medico_info=medico_info,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Erro ao criar usuário: {exc}")

    return {"id": user_id, "tipo_usuario": tipo}


@app.post("/auth/login")
def login(payload: LoginRequest):
    user = dao.get_user_by_email(payload.email)
    if not user:
        raise HTTPException(status_code=401, detail="Credenciais inválidas.")

    if not dao.check_password(payload.senha, user["senha_hash"]):
        raise HTTPException(status_code=401, detail="Credenciais inválidas.")

    return {
        "id": user["id"],
        "nome": user["nome"],
        "tipo_usuario": user["tipo_usuario"],
    }

@app.post("/consultas")
def agendar_consulta(payload: ConsultaCreate):
    try:
        consulta_id = dao.create_consulta(
            paciente_id=payload.paciente_id,
            medico_id=payload.medico_id,
            clinica_id=payload.clinica_id,
            data_consulta=payload.data_consulta,
            hora_inicio=payload.hora_inicio,
            tipo=payload.tipo,
            observacoes=payload.observacoes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Erro ao agendar: {exc}")

    return {"consulta_id": consulta_id, "status": "AGENDADA"}


@app.get("/consultas")
def listar_consultas(user_id: int, tipo_usuario: str):
    tipo = tipo_usuario.upper()
    if tipo not in {"PACIENTE", "MEDICO", "ADMIN"}:
        raise HTTPException(status_code=400, detail="tipo_usuario inválido.")

    consultas = dao.list_consultas_por_usuario(user_id, tipo)
    return {"consultas": consultas}


@app.post("/consultas/{consulta_id}/cancelar")
def cancelar_consulta(consulta_id: int):
    ok = dao.cancelar_consulta(consulta_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Consulta não encontrada.")
    return {"consulta_id": consulta_id, "status": "CANCELADA"}


@app.post("/disponibilidade")
def registrar_disponibilidade(payload: DisponibilidadeCreate):
    try:
        disp_id = dao.criar_disponibilidade(
            medico_id=payload.medico_id,
            dia_semana=payload.dia_semana,
            hora_inicio=payload.hora_inicio,
            hora_fim=payload.hora_fim,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Erro ao registrar: {exc}")

    return {"disponibilidade_id": disp_id}


@app.get("/disponibilidade/{medico_id}")
def listar_disponibilidade(medico_id: int):
    dados = dao.listar_disponibilidade(medico_id)
    return {"disponibilidade": dados}


@app.get("/relatorios/consultas_por_medico")
def relatorio_consultas_por_medico(inicio: Optional[str] = None, fim: Optional[str] = None):
    dados = dao.relatorio_consultas_por_medico(inicio, fim)
    return {"resultado": dados}


@app.get("/relatorios/consultas_por_tipo")
def relatorio_consultas_por_tipo(inicio: Optional[str] = None, fim: Optional[str] = None):
    dados = dao.relatorio_consultas_por_tipo(inicio, fim)
    return {"resultado": dados}


@app.post("/notificacoes")
def criar_notificacao(payload: NotificacaoCreate):
    try:
        notif_id = dao.registrar_notificacao(
            usuario_id=payload.usuario_id,
            mensagem=payload.mensagem,
            tipo_evento=payload.tipo_evento,
        )
        return {"notificacao_id": notif_id}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Erro ao criar notificação: {exc}")


@app.get("/notificacoes")
def listar_notificacoes(usuario_id: int, limite: int = 20):
    dados = dao.listar_notificacoes(usuario_id, limite)
    return {"notificacoes": dados}


@app.get("/admin/usuarios")
def admin_listar_usuarios():
    return {"usuarios": dao.listar_usuarios()}


@app.get("/admin/clinicas")
def admin_listar_clinicas():
    return {"clinicas": dao.listar_clinicas()}


class ClinicaCreate(BaseModel):
    nome: str
    endereco: Optional[str] = None
    telefone: Optional[str] = None
    email: Optional[str] = None


@app.post("/admin/clinicas")
def admin_criar_clinica(payload: ClinicaCreate):
    try:
        cid = dao.criar_clinica(payload.nome, payload.endereco, payload.telefone, payload.email)
        return {"id": cid}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Erro ao criar clínica: {exc}")


@app.delete("/admin/clinicas/{clinica_id}")
def admin_deletar_clinica(clinica_id: int):
    ok = dao.deletar_clinica(clinica_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Clínica não encontrada.")
    return {"id": clinica_id, "status": "removida"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
