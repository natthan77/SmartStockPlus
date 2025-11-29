import interface
from backup import fazer_backup

def iniciar_sistema():
    print("Iniciando o sistema Smart Stock...\n")
    interface.iniciar_interface()

if __name__ == "__main__":
    print("🔒 Verificando e criando backup automático antes de iniciar o sistema...\n")
    try:
        fazer_backup()
        print("✅ Backup realizado com sucesso!\n")
    except Exception as e:
        print(f"⚠️ Erro ao fazer backup automático: {e}\n")
    
    iniciar_sistema()
