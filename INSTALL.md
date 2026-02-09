# Guia de Download e Dependências

## 1. Visão geral

- Requisitos mínimos: **Python 3.8+** com **Tkinter** habilitado.
- Tudo roda apenas com a biblioteca padrão (sem `pip install`).
- Passos gerais: baixar o repositório, (opcional) criar venv, executar `python src/main.py`.

Nas seções abaixo, veja o passo a passo específico para cada sistema operacional.

## 2. Windows

1. **Instalar Python**
   - Baixe o instalador em <https://www.python.org/downloads/>.
   - Marque `Add python.exe to PATH` e mantenha o componente **tcl/tk and IDLE**.
2. **Verificar Tkinter**
   - Abra o PowerShell e execute `python -m tkinter`. Uma janela de teste deve aparecer.
3. **Baixar o projeto**
   - Com Git:
     ```powershell
     git clone <URL-do-repositorio> organizador-de-arquivos
     ```
   - Ou baixe o ZIP, extraia e renomeie a pasta.
4. **(Opcional) Ambiente virtual**
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```
5. **Executar**
   ```powershell
   python src\main.py
   ```

> **Se o Tkinter não aparecer:** abra novamente o instalador do Python (Painel de Controle > Programs > Python > Modify) e assegure-se de marcar **tcl/tk and IDLE**. Depois, rode `python -m tkinter` para confirmar.

## 3. macOS

1. **Instalar/confirmar Python 3**
   - Use o instalador oficial ou `brew install python`.
2. **Verificar Tkinter**
   - Rode `python3 -m tkinter`; se abrir a janela de teste, está pronto.
3. **Baixar o projeto** (Git ou ZIP, igual ao Windows).
4. **(Opcional) Ambiente virtual**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
5. **Executar**
   ```bash
   python3 src/main.py
   ```

> **Se `python3 -m tkinter` falhar:** reinstale o Python pelo site oficial (ele já traz o Tk), ou instale o pacote Tk separado com Homebrew: `brew install tcl-tk` e reinstale o Python apontando para essa instalação (`brew install python --with-tcl-tk` em versões antigas; em versões atuais, configure `PATH` para `/opt/homebrew/opt/tcl-tk/bin`).

## 4. Linux

### Debian/Ubuntu
1. `sudo apt install python3 python3-venv python3-tk`
2. Clone ou baixe o projeto.
3. (Opcional) `python3 -m venv .venv && source .venv/bin/activate`
4. `python3 src/main.py`

### Fedora
1. `sudo dnf install python3 python3-tkinter python3-virtualenv`
2. Clone/baixe o projeto.
3. (Opcional) `python3 -m venv .venv && source .venv/bin/activate`
4. `python3 src/main.py`

### Arch Linux
1. `sudo pacman -S python tk python-virtualenv`
2. Clone/baixe o projeto.
3. (Opcional) `python -m venv .venv && source .venv/bin/activate`
4. `python src/main.py`

## 5. Dicas finais

- Caso `python -m tkinter` falhe, reinstale o pacote Tk/Tcl conforme o sistema.
- A interface abre após `python src/main.py`. Escolha a pasta de origem, clique em “Atualizar lista” e configure as opções desejadas.
 - Sem Git instalado? No Windows use `winget install Git.Git` ou baixe em <https://git-scm.com/downloads>. No macOS, use `xcode-select --install` ou Homebrew (`brew install git`). No Linux, instale via gerenciador de pacotes (`sudo apt install git`, `sudo dnf install git`, `sudo pacman -S git`).

---

### Resumo rápido de instalação do Tkinter por sistema

- **Windows**: Reexecutar instalador do Python > Modify > habilitar **tcl/tk and IDLE**.
- **macOS**: Preferir instalador oficial (já inclui Tk). Alternativamente, `brew install tcl-tk` e reinstalar o Python apontando para essa instalação.
- **Debian/Ubuntu**: `sudo apt install python3-tk`
- **Fedora**: `sudo dnf install python3-tkinter`
- **Arch**: `sudo pacman -S tk`

Depois desses passos, sempre valide com `python -m tkinter` (ou `python3 -m tkinter`).
