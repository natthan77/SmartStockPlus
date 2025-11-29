# main.py
"""
Arquivo principal do projeto Smart Stock
Responsável por iniciar a aplicação gráfica.
"""

import interface


def iniciar_sistema():
    """
    Função principal para inicializar a interface gráfica.
    O arquivo interface.py deve conter a função iniciar_app().
    """
    try:
        interface.iniciar_app()

    except AttributeError:
        # ... (seu codigo de erro)
        raise AttributeError(
            "❌ Erro: A função 'iniciar_app()' não foi encontrada em interface.py.\n"
            "➡ Adicione ao final do arquivo interface.py o seguinte código:\n\n"
            "def iniciar_app():\n"
            "    app = App()\n"
            "    app.mainloop()"
        )

    except Exception as e:
        print(f"⚠ Erro inesperado ao iniciar o sistema: {e}")


if __name__ == "__main__":
    iniciar_sistema()