PAO FIADO PRO - INSTALACAO WINDOWS (PowerShell)

1. Extraia o ZIP e abra o PowerShell na pasta que contem app.py.
2. Crie o ambiente virtual:
   py -m venv .venv
3. Instale o Flask usando o Python desse ambiente:
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
4. Inicie:
   .\.venv\Scripts\python.exe app.py
5. Abra http://127.0.0.1:5000 no navegador.

Se seu Python gerenciado por uv nao tiver pip, use:
   uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt

O arquivo padaria.db e criado automaticamente na primeira execucao.
Faca copias de seguranca desse arquivo com o programa fechado.
Sistema local de uso inicial, sem login. Nao exponha na internet sem
adicionar autenticacao, protecao CSRF e configuracao segura de producao.
Valores sao digitados no formato brasileiro: 12,50.
