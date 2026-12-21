  este projeto e como o "claude code" e o "codex" foi inspirado neles que fis o strix code,

#como foi criado:

inicialmente feito com o qwen para o termux no android, mas usei o chatgpt para melhorar o projeto.

#como usar:

primeiro certifique-se de ter no minimo 2 chaves de api do "https://groq.com/", (so ouve testes com chave do groq, então não posso garantir o funcionamento com chaves do claude e do chatgpt).
depois de colocar as 2 chaves no .env , crie um venv, e não e erro o projeto usa apenas bibliotecas nativas do python, por isso não tem requiriments.txt (as chaves podem ser de contas diferentes, mas não testado, apenas na teoria)

agora, depois de criar o venv. execute 
```powershell
.\venv\Scripts\python.exe .\strix-code.py --web
```
depois de executar no teminal na pasta do projeto, o seu navegador deve abrir, se não, abra no endereço

http://127.0.0.1:8787/

e pronto :)
