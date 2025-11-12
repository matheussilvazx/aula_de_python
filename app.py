import os
import sys
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from dotenv import load_dotenv
import psycopg2
from psycopg2.extensions import register_adapter, AsIs
import decimal
import unicodedata

# Configurar encoding do sistema
if sys.platform.startswith('win'):
    os.system('chcp 65001 > nul')  # UTF-8 no Windows

# Configurar encoding padrão para todo o script
sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None
sys.stderr.reconfigure(encoding='utf-8') if hasattr(sys.stderr, 'reconfigure') else None

load_dotenv()

app = Flask(__name__)

# Configuração do PostgreSQL
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'uma-chave-secreta-muito-segura')

# String de conexão PostgreSQL
DATABASE_URL = os.environ.get('DATABASE_URL')
if not DATABASE_URL:
    DATABASE_URL = 'postgresql://postgres:senha@localhost:5432/imobiliaria'

app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'connect_args': {
        'client_encoding': 'utf8'
    }
}

db = SQLAlchemy(app)

# Adaptador para decimal
def adapt_decimal(d):
    return AsIs(str(d))

register_adapter(decimal.Decimal, adapt_decimal)

# Modelo Imovel
class Imovel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.Text, nullable=False)
    endereco = db.Column(db.String(200), nullable=False)
    cidade = db.Column(db.String(50), nullable=False)
    bairro = db.Column(db.String(50), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)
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
    
    def __repr__(self):
        return f'<Imovel {self.titulo}>'

# FUNÇÃO SANITIZAR MELHORADA
def sanitizar_texto(texto):
    """Limpa e normaliza texto com tratamento robusto de encoding"""
    if texto is None:
        return ""
    
    # Se já for string, garantir que está em UTF-8
    if isinstance(texto, str):
        try:
            # Tentar codificar para ver se é UTF-8 válido
            texto.encode('utf-8')
            return texto.strip()
        except UnicodeEncodeError:
            # Se falhar, normalizar
            texto = unicodedata.normalize('NFKD', texto)
            texto = texto.encode('ascii', 'ignore').decode('ascii')
            return texto.strip()
    
    # Se for bytes, decodificar
    elif isinstance(texto, bytes):
        try:
            # Tentar UTF-8 primeiro
            return texto.decode('utf-8').strip()
        except UnicodeDecodeError:
            try:
                # Tentar latin-1 como fallback
                return texto.decode('latin-1').strip()
            except UnicodeDecodeError:
                # Último recurso: ignorar caracteres problemáticos
                return texto.decode('utf-8', errors='ignore').strip()
    
    # Para outros tipos, converter para string
    return str(texto).strip()

# Função alternativa mais segura
def safe_string_conversion(texto):
    """Conversão segura de string com múltiplos fallbacks"""
    if texto is None:
        return ""
    
    try:
        if isinstance(texto, bytes):
            # Tentar diferentes encodings
            for encoding in ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    return texto.decode(encoding)
                except UnicodeDecodeError:
                    continue
            # Se todos falharem, usar replace
            return texto.decode('utf-8', errors='replace')
        else:
            return str(texto)
    except Exception as e:
        print(f"Erro na conversão de string: {e}")
        return ""

# Middleware para configurar encoding
@app.before_request
def before_request():
    """Configurar encoding antes de cada requisição"""
    try:
        # Configurar charset para a aplicação
        if request.method == 'POST' and request.content_type and 'form' in request.content_type:
            # Forçar encoding UTF-8 para forms
            if request.form:
                for key, value in request.form.items():
                    if isinstance(value, bytes):
                        request.form[key] = safe_string_conversion(value)
    except Exception as e:
        print(f"Debug - Erro no before_request: {e}")

@app.after_request
def after_request(response):
    """Configurar headers de encoding após cada requisição"""
    response.headers['Content-Type'] = 'text/html; charset=utf-8'
    return response

# Rotas
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/imoveis')
def listar_imoveis():
    try:
        cidade = request.args.get('cidade', '')
        tipo = request.args.get('tipo', '')
        valor_max = request.args.get('valor_max', '')
        
        query = Imovel.query
        
        if cidade:
            cidade_sanitizada = safe_string_conversion(cidade)
            query = query.filter(Imovel.cidade.ilike(f'%{cidade_sanitizada}%'))
        if tipo:
            tipo_sanitizado = safe_string_conversion(tipo)
            query = query.filter(Imovel.tipo == tipo_sanitizado)
        if valor_max:
            try:
                query = query.filter(Imovel.valor_aluguel <= float(valor_max))
            except ValueError:
                pass
        
        imoveis = query.filter(Imovel.disponivel == True).all()
        return render_template('listar_imoveis.html', imoveis=imoveis)
    except Exception as e:
        print(f"Erro em listar_imoveis: {e}")
        flash('Erro ao carregar imóveis', 'error')
        return render_template('listar_imoveis.html', imoveis=[])

@app.route('/imovel/cadastrar', methods=['GET', 'POST'])
def cadastrar_imovel():
    if request.method == 'POST':
        try:
            print("Debug - Iniciando cadastro de imóvel...")
            
            # Coletar e converter dados de forma segura
            form_data = {}
            for field in ['titulo', 'descricao', 'endereco', 'cidade', 'bairro', 'tipo']:
                raw_value = request.form.get(field, '')
                print(f"Debug - Campo {field} (tipo: {type(raw_value)}): {raw_value}")
                form_data[field] = safe_string_conversion(raw_value)
            
            # Debug dos dados convertidos
            print(f"Debug - Dados convertidos: {form_data}")
            
            # Validar dados obrigatórios
            if not all([form_data['titulo'], form_data['descricao'], form_data['endereco'], 
                       form_data['cidade'], form_data['bairro'], form_data['tipo']]):
                flash('Todos os campos obrigatórios devem ser preenchidos', 'error')
                return render_template('cadastrar_imovel.html')
            
            disponivel = 'disponivel' in request.form
            
            # Criar imóvel com dados sanitizados
            imovel = Imovel(
                titulo=form_data['titulo'],
                descricao=form_data['descricao'],
                endereco=form_data['endereco'],
                cidade=form_data['cidade'],
                bairro=form_data['bairro'],
                tipo=form_data['tipo'],
                quartos=int(request.form.get('quartos', 0)),
                banheiros=int(request.form.get('banheiros', 0)),
                vagas_garagem=int(request.form.get('vagas_garagem', 0)),
                area_total=float(request.form.get('area_total', 0)),
                area_util=float(request.form.get('area_util', 0)),
                valor_aluguel=float(request.form.get('valor_aluguel', 0)),
                condominio=float(request.form.get('condominio', 0)),
                iptu=float(request.form.get('iptu', 0)),
                disponivel=disponivel
            )
            
            db.session.add(imovel)
            db.session.commit()
            flash('Imóvel cadastrado com sucesso!', 'success')
            return redirect(url_for('listar_imoveis'))
            
        except Exception as e:
            db.session.rollback()
            error_msg = f'Erro ao cadastrar imóvel: {str(e)}'
            print(f"DEBUG - Erro completo: {repr(e)}")
            import traceback
            print(f"DEBUG - Traceback completo:\n{traceback.format_exc()}")
            flash('Erro ao cadastrar imóvel. Verifique os dados e tente novamente.', 'error')
    
    return render_template('cadastrar_imovel.html')

# ... (mantenha as outras rotas como editar_imovel, visualizar_imovel, etc.)

@app.route('/imovel/<int:id>')
def visualizar_imovel(id):
    imovel = Imovel.query.get_or_404(id)
    return render_template('visualizar_imovel.html', imovel=imovel)

@app.route('/imovel/<int:id>/editar', methods=['GET', 'POST'])
def editar_imovel(id):
    imovel = Imovel.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            # Usar conversão segura para todos os campos de texto
            imovel.titulo = safe_string_conversion(request.form.get('titulo', ''))
            imovel.descricao = safe_string_conversion(request.form.get('descricao', ''))
            imovel.endereco = safe_string_conversion(request.form.get('endereco', ''))
            imovel.cidade = safe_string_conversion(request.form.get('cidade', ''))
            imovel.bairro = safe_string_conversion(request.form.get('bairro', ''))
            imovel.tipo = safe_string_conversion(request.form.get('tipo', ''))
            
            # Campos numéricos
            imovel.quartos = int(request.form.get('quartos', 0))
            imovel.banheiros = int(request.form.get('banheiros', 0))
            imovel.vagas_garagem = int(request.form.get('vagas_garagem', 0))
            imovel.area_total = float(request.form.get('area_total', 0))
            imovel.area_util = float(request.form.get('area_util', 0))
            imovel.valor_aluguel = float(request.form.get('valor_aluguel', 0))
            imovel.condominio = float(request.form.get('condominio', 0))
            imovel.iptu = float(request.form.get('iptu', 0))
            imovel.disponivel = 'disponivel' in request.form
            
            db.session.commit()
            flash('Imóvel atualizado com sucesso!', 'success')
            return redirect(url_for('visualizar_imovel', id=imovel.id))
            
        except Exception as e:
            db.session.rollback()
            error_msg = f'Erro ao atualizar imóvel: {str(e)}'
            print(f"DEBUG - Erro detalhado: {repr(e)}")
            flash(error_msg, 'error')
    
    return render_template('editar_imovel.html', imovel=imovel)

@app.route('/imovel/<int:id>/excluir', methods=['POST'])
def excluir_imovel(id):
    imovel = Imovel.query.get_or_404(id)
    
    try:
        db.session.delete(imovel)
        db.session.commit()
        flash('Imóvel excluído com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir imóvel: {str(e)}', 'error')
    
    return redirect(url_for('listar_imoveis'))

@app.route('/api/imoveis')
def api_imoveis():
    imoveis = Imovel.query.filter_by(disponivel=True).all()
    return jsonify([{
        'id': imovel.id,
        'titulo': imovel.titulo,
        'cidade': imovel.cidade,
        'tipo': imovel.tipo,
        'quartos': imovel.quartos,
        'valor_aluguel': imovel.valor_aluguel
    } for imovel in imoveis])

# Criar alguns dados de exemplo
def criar_dados_exemplo():
    if not Imovel.query.first():
        imoveis_exemplo = [
            Imovel(
                titulo="Apartamento Centro",
                descricao="Excelente apartamento no centro da cidade",
                endereco="Rua Principal, 123",
                cidade="Sao Paulo",
                bairro="Centro",
                tipo="apartamento",
                quartos=2,
                banheiros=1,
                vagas_garagem=1,
                area_total=65,
                area_util=55,
                valor_aluguel=1500.00,
                condominio=300.00,
                iptu=100.00,
                disponivel=True
            )
        ]
        
        for imovel in imoveis_exemplo:
            db.session.add(imovel)
        db.session.commit()
        print("Dados de exemplo criados com sucesso!")

if __name__ == '__main__':
    with app.app_context():
        try:
            db.create_all()
            criar_dados_exemplo()
            print("Banco de dados configurado com sucesso!")
        except Exception as e:
            print(f"Erro ao configurar banco: {e}")
    
    app.run(debug=True, host='127.0.0.1', port=5000)