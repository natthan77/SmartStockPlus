import os
import shutil
import zipfile
from datetime import datetime

def fazer_backup():
    pasta_projeto = os.getcwd()
    pasta_backups = os.path.join(pasta_projeto, "backups")

    # Cria a pasta "backups" se não existir
    if not os.path.exists(pasta_backups):
        os.mkdir(pasta_backups)

    # Nome do arquivo ZIP com data e hora
    data_atual = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    nome_backup = f"Backup_SmartStock_{data_atual}.zip"
    caminho_backup = os.path.join(pasta_backups, nome_backup)

    # Pasta temporária
    pasta_temp = os.path.join(pasta_projeto, "backup_temp")
    if not os.path.exists(pasta_temp):
        os.mkdir(pasta_temp)

    itens_backup = [
        "estoque.db",
        "relatorios",
        "graficos",
        "main.py",
        "interface.py",
        "banco_dados.py",
        "iot.py",
        "relatorio.py",
        "graficos.py"
    ]

    print("\n🔄 Iniciando backup automático...\n")

    for item in itens_backup:
        caminho_item = os.path.join(pasta_projeto, item)
        if os.path.exists(caminho_item):
            destino_item = os.path.join(pasta_temp, os.path.basename(item))
            if os.path.isdir(caminho_item):
                shutil.copytree(caminho_item, destino_item, dirs_exist_ok=True)
            else:
                shutil.copy2(caminho_item, destino_item)
            print(f"✅ {item} copiado com sucesso.")
        else:
            print(f"⚠️ {item} não encontrado (pulando).")

    # Cria o ZIP final
    with zipfile.ZipFile(caminho_backup, "w", zipfile.ZIP_DEFLATED) as zipf:
        for pasta_atual, _, arquivos in os.walk(pasta_temp):
            for arquivo in arquivos:
                caminho_arquivo = os.path.join(pasta_atual, arquivo)
                zipf.write(caminho_arquivo, os.path.relpath(caminho_arquivo, pasta_temp))

    shutil.rmtree(pasta_temp)
    print(f"\n📦 Backup criado com sucesso: {nome_backup}\n")

    # Gerenciar histórico: manter apenas os 5 mais recentes
    backups_existentes = sorted(
        [os.path.join(pasta_backups, f) for f in os.listdir(pasta_backups) if f.endswith(".zip")],
        key=os.path.getmtime,
        reverse=True
    )

    if len(backups_existentes) > 5:
        antigos = backups_existentes[5:]
        for arquivo in antigos:
            os.remove(arquivo)
            print(f"🗑️ Backup antigo removido: {os.path.basename(arquivo)}")

    print(f"\n💾 Todos os backups estão salvos na pasta: {pasta_backups}\n")

if __name__ == "__main__":
    fazer_backup()
