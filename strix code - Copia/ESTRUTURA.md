# Estrutura do Strix Code

- `strix-code.py` inicia o programa.
- `strix_modules/01_core.py` contém configuração, memória e equipe.
- `strix_modules/02_tools.py` contém ferramentas e pesquisa.
- `strix_modules/03_model.py` contém chamadas ao modelo e contexto.
- `strix_modules/04_web_runtime.py` contém eventos, tarefas e estado web.
- `strix_modules/05_web_server.py` contém rotas HTTP e página base.
- `strix_modules/06_terminal.py` contém a inicialização web e o terminal.
- `strix_modules/07_extensions.py` contém integrações e extensões existentes.
- `strix_assets/` contém HTML, CSS e JavaScript. Os arquivos são reunidos ao iniciar.
- `tests/test_web.py` verifica página e troca de mensagens com resposta simulada.

Os módulos legados compartilham variáveis globais e são carregados na ordem numérica.
O módulo `08_projects.py` gerencia projetos e protege os arquivos do Strix.

O módulo `09_security.py` limita arquivos à pasta do projeto, bloqueia arquivos
sensíveis, comandos automáticos e endereços privados. A interface web aceita
apenas conexões locais. O Coder manual continua disponível.

O módulo `10_privacy.py` remove caminhos absolutos das mensagens enviadas ao
modelo. O modelo recebe o nome da pasta do projeto e caminhos relativos para
trabalhar nos arquivos. O caminho completo permanece no computador.

O módulo `11_effort.py` configura o esforço em Ajustes ou pelo comando
`/esforco`. O modo persistente revisa o resultado e repete enquanto a revisão
identificar problemas. Use Parar para cancelar. Esse modo ignora o teto de
tokens por resposta e pode gerar custos maiores. O limite de chamadas por minuto
continua sendo aplicado quando habilitado.

O módulo `12_game_testing.py` oferece testes de projeto, abertura de executáveis
e interação limitada à janela do processo iniciado no Windows. A análise visual
opcional usa as chaves Groq existentes e pede autorização antes de enviar cada
captura à Groq. `STRIX_VISION_MODEL` permite trocar o modelo visual padrão
`qwen/qwen3.8-27b`.
Jogos que usam entrada bruta ou renderização protegida podem ignorar mensagens
de janela ou produzir capturas pretas.

Para autorizar outros domínios públicos na leitura de páginas, configure
`STRIX_WEB_ALLOWED_HOSTS` com nomes separados por vírgulas no ambiente.
Redirecionamentos também precisam passar pelas verificações. A lista padrão
inclui serviços de pesquisa e documentação comuns.

O isolamento é aplicado às ferramentas do Strix. Processos externos e programas
executados manualmente no Coder continuam com as permissões do usuário do Windows.
Use uma conta ou ambiente isolado se precisar de uma barreira do sistema operacional.

Para testar no Windows

```powershell
.\venv\Scripts\python.exe .\tests\test_web.py
```
