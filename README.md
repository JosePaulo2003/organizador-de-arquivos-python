# Organizador de Arquivos (Python)

Aplicativo com interface gráfica (Tkinter) para organizar e renomear arquivos automaticamente, criando uma pasta em "Documentos" para os arquivos organizados.

- Pasta de destino padrão: `~/Documents/Arquivos Organizados`
- Organização por categoria (imagens, vídeos, documentos, áudios, compactados, instaladores, etc.)
- Renomeação sequencial (ex.: `foto_0001.jpg`, `foto_0002.jpg`), apenas para os arquivos selecionados
- Seleção manual dos arquivos a organizar (lista com múltipla seleção)
- Normalização e tratamento de conflitos de nome
- Opções de mover ou copiar, processamento recursivo e modo dry-run
- Registro de logs das operações em arquivo (organizador.log)

## Requisitos

- Python 3.8+
- Apenas bibliotecas da stdlib (sem dependências externas)

## Como usar

No diretório do projeto, execute:

```bash
python src/main.py
```

Passos na interface:

- Escolha a pasta de origem (ex.: Downloads)
- Clique em "Atualizar lista" para carregar os arquivos
- Selecione os arquivos desejados (suporta múltipla seleção)
- Escolha a pasta de destino (padrão: Documentos/Arquivos Organizados)
- Escolha entre:
  - Organizar por categorias (desmarque "Ativar renomeação sequencial")
  - Renomear sequencialmente (marque "Ativar renomeação sequencial" e configure base/início/padding)
- Opcional: marcar "Copiar" (para não mover), "Recursivo", "Manter árvore", "Dry-run" e "Verbose"
- Clique em "Organizar"

Ao final, a interface informa a conclusão e o log fica salvo na pasta de destino.

## Logs

Um arquivo `organizador.log` será criado na pasta de destino, contendo o histórico das operações.

## Observações

- A detecção de categoria é feita por extensão. Arquivos sem extensão ou com extensões desconhecidas vão para `outros/`.
- Nomes são normalizados (acentos, espaços e caracteres especiais) e conflitos são tratados automaticamente com sufixos numéricos.
- Em modo dry-run, a pasta de destino e o arquivo de log são criados para registrar as ações simuladas.

## Logs

Um arquivo `organizador.log` será criado na pasta de destino, contendo o histórico das operações.

## Observações

- A detecção de categoria é feita por extensão. Arquivos sem extensão ou com extensões desconhecidas vão para `outros/`.
- Nomes são normalizados (acentos, espaços e caracteres especiais) e conflitos são tratados automaticamente com sufixos numéricos.
