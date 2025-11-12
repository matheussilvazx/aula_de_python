from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Imovel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.Text, nullable=False)
    endereco = db.Column(db.String(200), nullable=False)
    cidade = db.Column(db.String(50), nullable=False)
    bairro = db.Column(db.String(50), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # casa, apartamento, comercial
    quartos = db.Column(db.Integer, nullable=False)
    banheiros = db.Column(db.Integer, nullable=False)
    vagas_garagem = db.Column(db.Integer, default=0)
    area_total = db.Column(db.Float, nullable=False)
    area_util = db.Column(db.Float, nullable=False)
    valor_aluguel = db.Column(db.Float, nullable=False)
    condominio = db.Column(db.Float, default=0)
    iptu = db.Column(db.Float, default=0)
    disponivel = db.Column(db.Boolean, default=True)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)
    fotos = db.Column(db.Text)  # URLs das fotos separadas por vírgula
    
    def __repr__(self):
        return f'<Imovel {self.titulo}>'