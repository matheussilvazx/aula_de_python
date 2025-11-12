import psycopg2
import sys

def fix_database_encoding():
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="imobiliaria",
            user="postgres",
            password="1234"
        )
        conn.set_client_encoding('UTF8')
        
        cursor = conn.cursor()
        
        # Verificar encoding atual
        cursor.execute("SHOW server_encoding;")
        server_encoding = cursor.fetchone()[0]
        print(f"Encoding do servidor: {server_encoding}")
        
        cursor.execute("SHOW client_encoding;")
        client_encoding = cursor.fetchone()[0]
        print(f"Encoding do cliente: {client_encoding}")
        
        # Forçar UTF-8
        cursor.execute("SET client_encoding TO 'UTF8';")
        
        print("Encoding configurado para UTF-8")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Erro: {e}")

if __name__ == "__main__":
    fix_database_encoding()