import psycopg2
from psycopg2 import OperationalError

def test_connection():
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="imobiliaria",
            user="postgres",
            password="1234"
        )
        print("✅ Conexão com PostgreSQL bem-sucedida!")
        
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        db_version = cursor.fetchone()
        print(f"📊 Versão do PostgreSQL: {db_version[0]}")
        
        cursor.close()
        conn.close()
        
    except OperationalError as e:
        print(f"❌ Erro de conexão: {e}")
        print("\nSoluções possíveis:")
        print("1. Verifique se o PostgreSQL está rodando")
        print("2. Verifique se o banco 'imobiliaria' existe")
        print("3. Verifique usuário e senha")
        print("4. Verifique se a porta 5432 está aberta")

if __name__ == "__main__":
    test_connection()