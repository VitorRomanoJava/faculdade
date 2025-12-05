-- Script básico do MySQL para o sistema ClinicBook.
-- Ele cria o banco, as tabelas principais e os relacionamentos iniciais.

-- Cria (caso não exista) e seleciona o banco usado pela aplicação.
CREATE DATABASE IF NOT EXISTS clinicbook
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE clinicbook;

-- Guarda dados de login/identidade comuns a qualquer papel.
CREATE TABLE IF NOT EXISTS usuario (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nome VARCHAR(150) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  senha_hash VARCHAR(255) NOT NULL,               -- armazene sempre hash da senha, nunca texto puro
  tipo_usuario ENUM('PACIENTE', 'MEDICO', 'ADMIN') NOT NULL DEFAULT 'PACIENTE',
  criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Dados extras específicos de pacientes.
CREATE TABLE IF NOT EXISTS paciente (
  id INT PRIMARY KEY,
  data_nascimento DATE,
  telefone VARCHAR(50),
  endereco VARCHAR(255),
  FOREIGN KEY (id) REFERENCES usuario(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Clínica onde médicos podem atender.
CREATE TABLE IF NOT EXISTS clinica (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nome VARCHAR(150) NOT NULL,
  endereco VARCHAR(255),
  telefone VARCHAR(50),
  email VARCHAR(150)
) ENGINE=InnoDB;

-- Dados extras de médicos (ligação opcional com clínica).
CREATE TABLE IF NOT EXISTS medico (
  id INT PRIMARY KEY,
  crm VARCHAR(50) NOT NULL,
  especialidade VARCHAR(100),
  clinica_id INT,
  FOREIGN KEY (id) REFERENCES usuario(id) ON DELETE CASCADE,
  FOREIGN KEY (clinica_id) REFERENCES clinica(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Faixas de horário que um médico deixa disponíveis.
CREATE TABLE IF NOT EXISTS disponibilidade_medico (
  id INT AUTO_INCREMENT PRIMARY KEY,
  medico_id INT NOT NULL,
  dia_semana TINYINT NOT NULL COMMENT '0=domingo, 6=sabado',
  hora_inicio TIME NOT NULL,
  hora_fim TIME NOT NULL,
  FOREIGN KEY (medico_id) REFERENCES medico(id) ON DELETE CASCADE,
  INDEX idx_disponibilidade_medico_dia (medico_id, dia_semana)
) ENGINE=InnoDB;

-- Consultas agendadas.
CREATE TABLE IF NOT EXISTS consulta (
  id INT AUTO_INCREMENT PRIMARY KEY,
  paciente_id INT NOT NULL,
  medico_id INT NOT NULL,
  clinica_id INT,
  data_consulta DATE NOT NULL,
  hora_inicio TIME NOT NULL,
  tipo ENUM('CLINICA', 'TELEMEDICINA') NOT NULL DEFAULT 'CLINICA',
  status ENUM('AGENDADA', 'CANCELADA', 'CONCLUIDA') NOT NULL DEFAULT 'AGENDADA',
  observacoes TEXT,
  criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (paciente_id) REFERENCES paciente(id) ON DELETE CASCADE,
  FOREIGN KEY (medico_id) REFERENCES medico(id) ON DELETE CASCADE,
  FOREIGN KEY (clinica_id) REFERENCES clinica(id) ON DELETE SET NULL,
  INDEX idx_consulta_medico_data (medico_id, data_consulta),
  INDEX idx_consulta_paciente_data (paciente_id, data_consulta)
) ENGINE=InnoDB;

-- Notificações simples para usuários (simulação de envio; aqui só registramos).
CREATE TABLE IF NOT EXISTS notificacao (
  id INT AUTO_INCREMENT PRIMARY KEY,
  usuario_id INT NOT NULL,
  mensagem TEXT NOT NULL,
  tipo_evento VARCHAR(100),
  criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (usuario_id) REFERENCES usuario(id) ON DELETE CASCADE,
  INDEX idx_notificacao_usuario (usuario_id)
) ENGINE=InnoDB;
