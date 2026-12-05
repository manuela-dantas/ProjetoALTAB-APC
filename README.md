## AltTab
**Plataforma desenvolvida para estudantes de APC com objetivos de tirar dúvidas sobre as tematicas da matéria**

**Requisitos:** 
- **Python 3.11** (versões 3.13 ou superiores não são compatíveis com o Open WebUI, usado para testes)
- **Ollama**: https://ollama.com/download
- **Git** e uma conta no **GitHub**
- **VS Code** (opcional, mas recomendado)

### Recursos de máquina
- Cerca de **3,5 GB de disco** para os modelos (`qwen3.5:4b` e `nomic-embed-text`)
- **8 GB de RAM** ou mais recomendados
- Conexão com a internet apenas para baixar os modelos e os pacotes Python

O modelo roda na CPU quando não há placa de vídeo compatível. Nesse caso, as respostas podem levar de dezenas de segundos a alguns minutos.

## Como rodar

### Passo a passo (PowerShell)

```powershell
git clone https://github.com/manuela-dantas/ProjetoALTAB-APC.git
cd ProjetoALTAB-APC
py install 3.11
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
pip install streamlit requests
winget install Ollama.Ollama
ollama pull qwen3.5:4b
streamlit run app.py
```
