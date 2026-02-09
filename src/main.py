import logging
import os
import shutil
import sys
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple, List, Optional
try:
    # Importação opcional para GUI
    import tkinter as tk
    from tkinter import filedialog, messagebox
    from tkinter import ttk
except Exception:  # pragma: no cover - ambiente sem Tk
    tk = None
    filedialog = None
    messagebox = None
    ttk = None

# ---------------------------
# Configurações e Categorias
# ---------------------------
CATEGORIAS: Dict[str, Tuple[str, ...]] = {
    "imagens": (
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tif", ".tiff", ".svg", ".ico",
        ".jfif", ".pjpeg", ".pjp",
        # Formatos HEIF/HEIC
        ".heic", ".heif",
        # RAWs comuns
        ".raw", ".arw", ".cr2", ".cr3", ".nef", ".orf", ".rw2", ".dng",
    ),
    "videos": (
        ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v",
    ),
    "documentos": (
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".rtf", ".odt", ".csv",
    ),
    "audios": (
        ".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a",
    ),
    "compactados": (
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2",
    ),
    "instaladores": (
        ".exe", ".msi", ".deb", ".rpm", ".dmg",
    ),
    "codigos": (
        ".py", ".js", ".ts", ".java", ".c", ".cpp", ".cs", ".go", ".rs", ".php", ".html", ".css", ".json", ".yml", ".yaml", ".xml",
    ),
}

NOME_PASTA_PADRAO = "Arquivos Organizados"
ARQUIVO_LOG = "organizador.log"

# ---------------------------
# Tema moderno
# ---------------------------
APP_BG = "#f5f7fb"
CARD_BG = "#ffffff"
BORDER_COLOR = "#e2e8f0"
ENTRY_BG = "#f8fafc"
TEXT_PRIMARY = "#0f172a"
TEXT_MUTED = "#475569"
ACCENT_COLOR = "#2563eb"
ACCENT_DARK = "#1d4ed8"
FONT_BASE = ("Segoe UI", 10)
FONT_SECTION = ("Segoe UI Semibold", 10)
MONO_FONT = ("JetBrains Mono", 9)


def apply_modern_theme(root: "tk.Widget") -> None:
    if root is None or tk is None:
        return

    try:
        root.configure(bg=APP_BG)
    except Exception:
        pass

    if ttk is not None:
        try:
            style = ttk.Style()
            style.theme_use("clam")
            style.configure(
                "Modern.Horizontal.TProgressbar",
                troughcolor=BORDER_COLOR,
                bordercolor=BORDER_COLOR,
                background=ACCENT_COLOR,
                lightcolor=ACCENT_COLOR,
                darkcolor=ACCENT_COLOR,
            )
        except Exception:
            pass

    def restyle_option_menus(widget: "tk.Widget") -> None:
        if isinstance(widget, tk.OptionMenu):
            widget.configure(
                bg=CARD_BG,
                fg=TEXT_PRIMARY,
                highlightthickness=0,
                activebackground="#dbeafe",
                activeforeground=TEXT_PRIMARY,
                font=FONT_BASE,
            )
            menu = widget["menu"]
            menu.configure(
                tearoff=False,
                bg=CARD_BG,
                fg=TEXT_PRIMARY,
                activebackground="#dbeafe",
                activeforeground=TEXT_PRIMARY,
                font=FONT_BASE,
            )
        for child in widget.winfo_children():
            restyle_option_menus(child)

    restyle_option_menus(root)


# ---------------------------
# Utilitários
# ---------------------------

def caminho_documentos() -> Path:
    """Tenta resolver a pasta Documentos do usuário de forma multiplataforma."""
    home = Path.home()
    # Em Windows, usualmente é %USERPROFILE%/Documents
    candidatos = [
        home / "Documents",
        home / "Documentos",
    ]
    for c in candidatos:
        if c.exists():
            return c
    # Fallback para home se não houver
    return home


def destino_padrao() -> Path:
    return caminho_documentos() / NOME_PASTA_PADRAO


def normalizar_nome(nome: str) -> str:
    """Normaliza o nome de arquivo: remove acentos, troca espaços por _ e remove caracteres inválidos."""
    # Separa base e extensão para preservar a extensão
    base, ext = os.path.splitext(nome)
    nfkd = unicodedata.normalize("NFKD", base)
    sem_acentos = "".join([c for c in nfkd if not unicodedata.combining(c)])
    # Substitui espaços por underscore
    sem_acentos = sem_acentos.replace(" ", "_")
    # Remove caracteres problemáticos
    permitido = "-_.()[]{}abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    limpo = "".join(ch for ch in sem_acentos if ch in permitido)
    # Evita base vazia
    if not limpo:
        limpo = "arquivo"
    return limpo + ext.lower()


def detectar_categoria(path: Path) -> str:
    ext = path.suffix.lower()
    for categoria, exts in CATEGORIAS.items():
        if ext in exts:
            return categoria
    return "outros"


def resolver_conflito_nome(dest_dir: Path, nome: str) -> str:
    """Se existir conflito, acrescenta sufixo _1, _2, ... antes da extensão."""
    base, ext = os.path.splitext(nome)
    candidato = nome
    i = 1
    while (dest_dir / candidato).exists():
        candidato = f"{base}_{i}{ext}"
        i += 1
    return candidato


# ---------------------------
# Modo de renomeação sequencial
# ---------------------------

def organizar_sequencial(
    origem: Path,
    destino_base: Path,
    copiar: bool = False,
    recursivo: bool = False,
    dry_run: bool = False,
    base_nome: str = "arquivo",
    inicio: int = 1,
    pad: int = 4,
    verbose: bool = False,
) -> None:
    """
    Renomeia arquivos da origem em ordem (por data de modificação) para o destino,
    usando nomes sequenciais BASE_0001.ext, preservando a extensão.

    O destino utilizado será destino_base/"sequenciais"/YYYYMMDD-HHMMSS
    """
    destino = destino_base / "sequenciais" / datetime.now().strftime("%Y%m%d-%H%M%S")
    logger = configurar_logger(destino, verbose=verbose)

    if not origem.exists() or not origem.is_dir():
        print(f"Origem inválida: {origem}")
        return

    destino.mkdir(parents=True, exist_ok=True)

    iterator = origem.rglob("*") if recursivo else origem.glob("*")
    arquivos = [p for p in iterator if p.is_file()]
    # Ordena por data de modificação (antigos primeiro)
    arquivos.sort(key=lambda p: p.stat().st_mtime)

    logger.info(
        "Renomeação sequencial | origem=%s destino=%s copiar=%s recursivo=%s dry_run=%s base=%s inicio=%s pad=%s",
        origem, destino, copiar, recursivo, dry_run, base_nome, inicio, pad,
    )

    seq = inicio
    afetados = 0
    for arq in arquivos:
        ext = arq.suffix.lower()
        nome_seq = f"{normalizar_nome(base_nome)}_{seq:0{pad}d}{ext}"
        nome_final = resolver_conflito_nome(destino, nome_seq)
        destino_final = destino / nome_final

        acao = "COPIAR" if copiar else "MOVER"
        msg = f"{acao}: {arq} -> {destino_final}"

        if dry_run:
            logger.info("[DRY-RUN] %s", msg)
            seq += 1
            continue

        try:
            if copiar:
                shutil.copy2(arq, destino_final)
            else:
                shutil.move(str(arq), str(destino_final))
            logger.info(msg)
            afetados += 1
            seq += 1
        except Exception as e:
            logger.error("Falha ao processar %s -> %s: %s", arq, destino_final, e)

    logger.info("Concluído (sequencial): %s arquivos processados.", afetados)


# ---------------------------
# Operações orientadas a lista de arquivos (selecionados na GUI)
# ---------------------------

def listar_arquivos(origem: Path, recursivo: bool) -> List[Path]:
    it = origem.rglob("*") if recursivo else origem.glob("*")
    return [p for p in it if p.is_file()]


def organizar_arquivos(
    arquivos: List[Path],
    origem_base: Path,
    destino: Path,
    copiar: bool,
    manter_arvore: bool,
    dry_run: bool,
    verbose: bool,
) -> None:
    logger = configurar_logger(destino, verbose=verbose)
    destino.mkdir(parents=True, exist_ok=True)

    total = len(arquivos)
    afetados = 0
    for item in arquivos:
        categoria = detectar_categoria(item)
        rel_dir = Path()
        if manter_arvore:
            try:
                rel_dir = item.parent.relative_to(origem_base)
            except ValueError:
                rel_dir = Path()

        destino_categoria = destino / categoria / rel_dir
        destino_categoria.mkdir(parents=True, exist_ok=True)

        nome_normalizado = normalizar_nome(item.name)
        nome_final = resolver_conflito_nome(destino_categoria, nome_normalizado)
        destino_final = destino_categoria / nome_final

        acao = "COPIAR" if copiar else "MOVER"
        mensagem = f"{acao}: {item} -> {destino_final}"

        if dry_run:
            logger.info("[DRY-RUN] %s", mensagem)
            continue

        try:
            if copiar:
                shutil.copy2(item, destino_final)
            else:
                shutil.move(str(item), str(destino_final))
            logger.info(mensagem)
            afetados += 1
        except Exception as e:
            logger.error("Falha ao processar %s -> %s: %s", item, destino_final, e)

    logger.info("Concluído (seleção): %s arquivos selecionados, %s %s.", total, afetados, "copiados" if copiar else "movidos")


def organizar_sequencial_arquivos(
    arquivos: List[Path],
    destino_base: Path,
    copiar: bool,
    dry_run: bool,
    base_nome: str,
    inicio: int,
    pad: int,
    verbose: bool,
    destino_dir_override: Optional[Path] = None,
) -> None:
    destino = destino_dir_override or (destino_base / "sequenciais" / datetime.now().strftime("%Y%m%d-%H%M%S"))
    logger = configurar_logger(destino, verbose=verbose)
    destino.mkdir(parents=True, exist_ok=True)

    arquivos_ordenados = sorted(arquivos, key=lambda p: p.stat().st_mtime)

    seq = inicio
    afetados = 0
    for arq in arquivos_ordenados:
        ext = arq.suffix.lower()
        nome_seq = f"{normalizar_nome(base_nome)}_{seq:0{pad}d}{ext}"
        nome_final = resolver_conflito_nome(destino, nome_seq)
        destino_final = destino / nome_final

        acao = "COPIAR" if copiar else "MOVER"
        msg = f"{acao}: {arq} -> {destino_final}"

        if dry_run:
            logger.info("[DRY-RUN] %s", msg)
            seq += 1
            continue

        try:
            if copiar:
                shutil.copy2(arq, destino_final)
            else:
                shutil.move(str(arq), str(destino_final))
            logger.info(msg)
            afetados += 1
            seq += 1
        except Exception as e:
            logger.error("Falha ao processar %s -> %s: %s", arq, destino_final, e)

    logger.info("Concluído (sequencial - seleção): %s arquivos processados.", afetados)


# ---------------------------
# Logging
# ---------------------------

def configurar_logger(destino: Path, verbose: bool = False) -> logging.Logger:
    destino.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("organizador")
    logger.setLevel(logging.DEBUG)

    # Evita adicionar múltiplos handlers ao reconfigurar
    if not logger.handlers:
        formato = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        arquivo_log = destino / ARQUIVO_LOG
        fh = logging.FileHandler(str(arquivo_log), encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(formato)
        logger.addHandler(fh)

        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.INFO if not verbose else logging.DEBUG)
        ch.setFormatter(formato)
        logger.addHandler(ch)

    return logger


# ---------------------------
# Operações de organização
# ---------------------------

def organizar(
    origem: Path,
    destino: Path,
    copiar: bool = False,
    recursivo: bool = True,
    dry_run: bool = False,
    manter_arvore: bool = False,
    verbose: bool = False,
) -> None:
    logger = configurar_logger(destino, verbose=verbose)

    if not origem.exists() or not origem.is_dir():
        print(f"Origem inválida: {origem}")
        return

    logger.info(
        "Iniciando organização | origem=%s destino=%s copiar=%s recursivo=%s dry_run=%s manter_arvore=%s",
        origem, destino, copiar, recursivo, dry_run, manter_arvore,
    )

    destino.mkdir(parents=True, exist_ok=True)

    # Caminhar pelos arquivos
    if recursivo:
        iterator = origem.rglob("*")
    else:
        iterator = origem.glob("*")

    total = 0
    afetados = 0

    for item in iterator:
        if item.is_dir():
            continue
        total += 1

        categoria = detectar_categoria(item)
        rel_dir = Path()
        if manter_arvore:
            try:
                rel_dir = item.parent.relative_to(origem)
            except ValueError:
                rel_dir = Path()

        destino_categoria = destino / categoria / rel_dir
        destino_categoria.mkdir(parents=True, exist_ok=True)

        nome_normalizado = normalizar_nome(item.name)
        nome_final = resolver_conflito_nome(destino_categoria, nome_normalizado)
        destino_final = destino_categoria / nome_final

        acao = "COPIAR" if copiar else "MOVER"
        mensagem = f"{acao}: {item} -> {destino_final}"

        if dry_run:
            logger.info("[DRY-RUN] %s", mensagem)
            continue

        try:
            if copiar:
                shutil.copy2(item, destino_final)
            else:
                # Tenta mover; se mover para dentro da mesma unidade funciona bem.
                # Em cross-device, o shutil.move faz copy2 + remove automaticamente.
                shutil.move(str(item), str(destino_final))
            logger.info(mensagem)
            afetados += 1
        except Exception as e:
            logger.error("Falha ao processar %s -> %s: %s", item, destino_final, e)

    logger.info("Concluído: %s arquivos varridos, %s arquivos %s.", total, afetados, "copiados" if copiar else "movidos")


# (run_gui e main guard movidos para o final do arquivo, após a definição da GUI)


# ---------------------------
# GUI com Tkinter
# ---------------------------

class OrganizerGUI(tk.Tk):
    def __init__(self, origem: str = "", destino: str = "") -> None:
        super().__init__()
        self.title("Organizador de Arquivos")
        self.geometry("980x640")
        self.configure(bg=APP_BG)

        # Variáveis
        self.var_origem = tk.StringVar(value=origem or str(Path.home() / "Downloads"))
        self.var_destino = tk.StringVar(value=destino or str(destino_padrao()))
        self.var_copiar = tk.BooleanVar(value=False)
        self.var_recursivo = tk.BooleanVar(value=True)
        self.var_manter_arvore = tk.BooleanVar(value=False)
        self.var_dry_run = tk.BooleanVar(value=False)
        self.var_verbose = tk.BooleanVar(value=False)

        # Sequencial
        self.var_sequencial = tk.BooleanVar(value=True)
        self.var_base_nome = tk.StringVar(value="arquivo")
        self.var_inicio = tk.IntVar(value=1)
        self.var_pad = tk.IntVar(value=4)

        # Pasta única
        self.var_pasta_unica = tk.BooleanVar(value=False)
        self.var_nome_pasta = tk.StringVar(value="Minha Pasta")

        # Dados
        self.arquivos: List[Path] = []
        self.arquivos_exibidos: List[Path] = []  # respeita filtro

        # Widgets auxiliares
        self.lst_arquivos: tk.Listbox
        self.lbl_contagem_total: tk.Label
        self.lbl_contagem_imgs: tk.Label
        self.var_filtro = tk.StringVar(value="Todos")  # Valores exibidos: Todos, Imagens, Vídeos, Documentos, Áudios, Compactados, Instaladores, Códigos, Outros
        self._mapa_filtros = {
            "Todos": None,
            "Imagens": "imagens",
            "Vídeos": "videos",
            "Documentos": "documentos",
            "Áudios": "audios",
            "Compactados": "compactados",
            "Instaladores": "instaladores",
            "Códigos": "codigos",
            "Outros": "outros",
        }

        self._build_widgets()
        apply_modern_theme(self)

    def _build_widgets(self) -> None:
        # Origem
        frm1 = self._create_section("Origem")
        frm1.columnconfigure(0, weight=1)
        self._styled_entry(frm1, textvariable=self.var_origem).grid(row=0, column=0, padx=(16, 8), pady=10, sticky="ew")
        self._button(frm1, "Procurar...", command=self._escolher_origem).grid(row=0, column=1, padx=4, pady=10)
        self._button(frm1, "Atualizar lista", command=self._carregar_arquivos, variant="secondary").grid(row=0, column=2, padx=(4, 16), pady=10)

        # Destino
        frm2 = self._create_section("Destino")
        frm2.columnconfigure(0, weight=1)
        self._styled_entry(frm2, textvariable=self.var_destino).grid(row=0, column=0, padx=(16, 8), pady=10, sticky="ew")
        self._button(frm2, "Procurar...", command=self._escolher_destino).grid(row=0, column=1, padx=(4, 16), pady=10)

        # Opções base
        frm3 = self._create_section("Opções")
        checks = tk.Frame(frm3, bg=CARD_BG)
        checks.pack(fill="x", padx=16, pady=4)
        self._checkbutton(checks, "Copiar (não mover)", self.var_copiar).pack(side="left", padx=(0, 12))
        self._checkbutton(checks, "Recursivo", self.var_recursivo, command=self._carregar_arquivos).pack(side="left", padx=(0, 12))
        self._checkbutton(checks, "Manter árvore", self.var_manter_arvore).pack(side="left", padx=(0, 12))
        self._checkbutton(checks, "Dry-run", self.var_dry_run).pack(side="left", padx=(0, 12))
        self._checkbutton(checks, "Verbose", self.var_verbose).pack(side="left", padx=(0, 12))

        # Pasta única
        frm3b = self._create_section("Pasta única")
        frm3b.columnconfigure(2, weight=1)
        self._checkbutton(frm3b, "Usar pasta única", self.var_pasta_unica).grid(row=0, column=0, padx=16, pady=12, sticky="w")
        tk.Label(frm3b, text="Nome:", bg=CARD_BG, fg=TEXT_PRIMARY, font=FONT_BASE).grid(row=0, column=1, sticky="e", pady=12)
        self._styled_entry(frm3b, textvariable=self.var_nome_pasta).grid(row=0, column=2, sticky="ew", padx=(6, 16), pady=12)

        # Lista de arquivos
        frm_list = self._create_section("Arquivos (selecione quais deseja organizar)", fill="both", expand=True)
        frm_list.columnconfigure(0, weight=1)
        frm_list.rowconfigure(1, weight=1)

        topbar = tk.Frame(frm_list, bg=CARD_BG)
        topbar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=16, pady=(12, 6))
        tk.Label(topbar, text="Filtro:", bg=CARD_BG, fg=TEXT_MUTED, font=FONT_BASE).pack(side="left")
        tk.OptionMenu(
            topbar,
            self.var_filtro,
            "Todos",
            "Imagens",
            "Vídeos",
            "Documentos",
            "Áudios",
            "Compactados",
            "Instaladores",
            "Códigos",
            "Outros",
            command=lambda *_: self._carregar_arquivos(),
        ).pack(side="left", padx=(8, 0))
        self.lbl_contagem_imgs = tk.Label(topbar, text="Imagens: 0", bg=CARD_BG, fg=TEXT_MUTED, font=FONT_BASE)
        self.lbl_contagem_imgs.pack(side="right")
        self.lbl_contagem_total = tk.Label(topbar, text="Total: 0", bg=CARD_BG, fg=TEXT_MUTED, font=FONT_BASE)
        self.lbl_contagem_total.pack(side="right", padx=(0, 12))

        left = tk.Frame(frm_list, bg=CARD_BG)
        left.grid(row=1, column=0, sticky="nsew", padx=(16, 8), pady=(0, 16))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)
        scrollbar = tk.Scrollbar(left, orient="vertical")
        self.lst_arquivos = tk.Listbox(
            left,
            selectmode="extended",
            yscrollcommand=scrollbar.set,
            bg=ENTRY_BG,
            fg=TEXT_PRIMARY,
            font=MONO_FONT,
            relief="flat",
            selectbackground="#c7d2fe",
            selectforeground=TEXT_PRIMARY,
            highlightthickness=0,
        )
        self.lst_arquivos.grid(row=0, column=0, sticky="nsew")
        scrollbar.config(command=self.lst_arquivos.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")

        right = tk.Frame(frm_list, bg=CARD_BG)
        right.grid(row=1, column=1, sticky="ns", padx=(8, 16), pady=(0, 16))
        self._button(right, "Selecionar tudo", command=self._selecionar_tudo, variant="secondary").pack(fill="x", pady=4)
        self._button(right, "Limpar seleção", command=self._limpar_selecao, variant="secondary").pack(fill="x", pady=4)
        self._button(right, "Inverter seleção", command=self._inverter_selecao, variant="secondary").pack(fill="x", pady=4)
        tk.Label(right, text="para múltiplos; use Shift", bg=CARD_BG, fg=TEXT_MUTED, wraplength=180, justify="left", font=FONT_BASE).pack(pady=(12, 0))

        # Modo sequencial
        frm4 = self._create_section("Renomeação Sequencial")
        frm4.columnconfigure(1, weight=1)
        tk.Checkbutton(
            frm4,
            text="Ativar renomeação sequencial",
            variable=self.var_sequencial,
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            selectcolor=CARD_BG,
            activebackground=CARD_BG,
            font=FONT_SECTION,
        ).grid(row=0, column=0, columnspan=6, sticky="w", padx=16, pady=(12, 4))
        campos = [
            ("Base do nome:", self.var_base_nome, 0),
            ("Início:", self.var_inicio, 2),
            ("Padding:", self.var_pad, 4),
        ]
        for label, var, col in campos:
            tk.Label(frm4, text=label, bg=CARD_BG, fg=TEXT_MUTED, font=FONT_BASE).grid(row=1, column=col, sticky="e", padx=(16, 6), pady=(0, 16))
            entry = self._styled_entry(frm4, textvariable=var if isinstance(var, tk.StringVar) else None, width=12)
            entry_var = var
            entry.configure(textvariable=entry_var)
            entry.grid(row=1, column=col + 1, sticky="w", padx=(0, 16), pady=(0, 16))

        # Ações
        frm5 = tk.Frame(self, bg=APP_BG)
        frm5.pack(fill="x", padx=18, pady=12)
        self._button(frm5, "Organizar", command=self._executar, variant="primary").pack(side="right")
        self._button(frm5, "Sair", command=self.destroy, variant="secondary").pack(side="right", padx=(0, 12))

        # Carrega arquivos inicialmente
        self.after(100, self._carregar_arquivos)

    def _create_section(self, title: str, fill: str = "x", expand: bool = False) -> tk.Frame:
        container = tk.Frame(self, bg=APP_BG)
        container.pack(fill=fill, expand=expand, padx=18, pady=8)
        tk.Label(container, text=title, font=FONT_SECTION, fg=TEXT_PRIMARY, bg=APP_BG).pack(anchor="w", pady=(0, 6))
        card = tk.Frame(container, bg=CARD_BG, bd=0, highlightbackground=BORDER_COLOR, highlightthickness=1)
        card.pack(fill=fill, expand=expand)
        return card

    def _styled_entry(self, parent: "tk.Widget", **kwargs) -> tk.Entry:
        base_kwargs = {
            "bg": ENTRY_BG,
            "fg": TEXT_PRIMARY,
            "insertbackground": ACCENT_DARK,
            "relief": "flat",
            "highlightthickness": 1,
            "highlightbackground": BORDER_COLOR,
            "highlightcolor": ACCENT_COLOR,
            "font": FONT_BASE,
            "borderwidth": 0,
        }
        base_kwargs.update(kwargs)
        return tk.Entry(parent, **base_kwargs)

    def _button(self, parent: "tk.Widget", text: str, *, command=None, variant: str = "primary") -> tk.Button:
        palette = {
            "primary": {"bg": ACCENT_COLOR, "fg": "white", "activebg": ACCENT_DARK, "border": 0},
            "secondary": {"bg": CARD_BG, "fg": ACCENT_COLOR, "activebg": "#e0e7ff", "border": 1},
        }
        colors = palette.get(variant, palette["primary"])
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=colors["bg"],
            fg=colors["fg"],
            activebackground=colors["activebg"],
            activeforeground=colors["fg"],
            font=FONT_SECTION if variant == "primary" else FONT_BASE,
            relief="flat",
            bd=colors["border"],
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            padx=12,
            pady=6,
            cursor="hand2",
        )
        return btn

    def _checkbutton(self, parent: "tk.Widget", text: str, variable: "tk.Variable", command=None) -> tk.Checkbutton:
        return tk.Checkbutton(
            parent,
            text=text,
            variable=variable,
            command=command,
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
            activebackground=CARD_BG,
            selectcolor=CARD_BG,
            font=FONT_BASE,
            highlightthickness=0,
            padx=4,
        )

    def _escolher_origem(self) -> None:
        if filedialog is None:
            return
        pasta = filedialog.askdirectory(title="Selecione a pasta de origem", initialdir=str(Path.home()))
        if pasta:
            self.var_origem.set(pasta)
            self._carregar_arquivos()

    def _escolher_destino(self) -> None:
        if filedialog is None:
            return
        pasta = filedialog.askdirectory(title="Selecione a pasta de destino", initialdir=str(destino_padrao().parent))
        if pasta:
            self.var_destino.set(pasta)

    def _executar(self) -> None:
        origem = Path(self.var_origem.get()).expanduser().resolve()
        destino = Path(self.var_destino.get()).expanduser().resolve()

        try:
            sel = list(self.lst_arquivos.curselection())
            if not sel:
                if messagebox:
                    messagebox.showwarning("Seleção vazia", "Selecione ao menos um arquivo na lista.")
                return
            arquivos_sel = [self.arquivos_exibidos[i] for i in sel]

            # Resolve pasta de saída
            destino_final_dir = destino
            if self.var_pasta_unica.get():
                nome = normalizar_nome(self.var_nome_pasta.get().strip() or "Minha Pasta")
                # remove extensão se houver por engano
                nome = os.path.splitext(nome)[0]
                destino_final_dir = destino / nome
                destino_final_dir.mkdir(parents=True, exist_ok=True)

            if self.var_sequencial.get():
                organizar_sequencial_arquivos(
                    arquivos=arquivos_sel,
                    destino_base=destino,
                    destino_dir_override=destino_final_dir if self.var_pasta_unica.get() else None,
                    copiar=self.var_copiar.get(),
                    dry_run=self.var_dry_run.get(),
                    base_nome=self.var_base_nome.get(),
                    inicio=int(self.var_inicio.get()),
                    pad=int(self.var_pad.get()),
                    verbose=self.var_verbose.get(),
                )
            else:
                organizar_arquivos(
                    arquivos=arquivos_sel,
                    origem_base=origem,
                    destino=destino_final_dir,
                    copiar=self.var_copiar.get(),
                    manter_arvore=False if self.var_pasta_unica.get() else self.var_manter_arvore.get(),
                    dry_run=self.var_dry_run.get(),
                    verbose=self.var_verbose.get(),
                )
            if messagebox:
                messagebox.showinfo("Concluído", "Processo finalizado. Veja o log na pasta de destino.")
        except Exception as e:
            if messagebox:
                messagebox.showerror("Erro", str(e))
            else:
                print("Erro:", e)

    def _carregar_arquivos(self) -> None:
        origem = Path(self.var_origem.get()).expanduser().resolve()
        if not origem.exists() or not origem.is_dir():
            if messagebox:
                messagebox.showwarning("Origem inválida", "Escolha uma pasta de origem válida.")
            return
        self.arquivos = listar_arquivos(origem, self.var_recursivo.get())
        # Atualiza contadores
        total = len(self.arquivos)
        imgs = sum(1 for p in self.arquivos if p.suffix.lower() in CATEGORIAS.get("imagens", ()))
        if hasattr(self, "lbl_contagem_total"):
            self.lbl_contagem_total.config(text=f"Total: {total}")
        if hasattr(self, "lbl_contagem_imgs"):
            self.lbl_contagem_imgs.config(text=f"Imagens: {imgs}")

        # Aplica filtro
        filtro_label = self.var_filtro.get()
        chave = self._mapa_filtros.get(filtro_label)
        if chave is None:
            # Todos
            self.arquivos_exibidos = list(self.arquivos)
        elif chave == "outros":
            # Arquivos cuja extensão não está em nenhuma categoria conhecida
            todas_exts = set()
            for exts in CATEGORIAS.values():
                for e in exts:
                    todas_exts.add(e)
            self.arquivos_exibidos = [p for p in self.arquivos if p.suffix.lower() not in todas_exts]
        else:
            self.arquivos_exibidos = [p for p in self.arquivos if p.suffix.lower() in CATEGORIAS.get(chave, ())]

        self.lst_arquivos.delete(0, tk.END)
        for p in self.arquivos_exibidos:
            try:
                rel = p.relative_to(origem)
            except ValueError:
                rel = p.name
            self.lst_arquivos.insert(tk.END, str(rel))
        # Atualiza opção de filtro com estilo
        apply_modern_theme(self)

    def _selecionar_tudo(self) -> None:
        self.lst_arquivos.select_set(0, tk.END)

    def _limpar_selecao(self) -> None:
        self.lst_arquivos.select_clear(0, tk.END)

    def _inverter_selecao(self) -> None:
        sel_set = set(self.lst_arquivos.curselection())
        self.lst_arquivos.select_clear(0, tk.END)
        for i in range(len(self.arquivos)):
            if i not in sel_set:
                self.lst_arquivos.select_set(i)


# ---------------------------
# Inicialização (após definição da GUI)
# ---------------------------

class SplashScreen(tk.Toplevel):
    def __init__(self, master: "tk.Tk") -> None:
        super().__init__(master)
        self.overrideredirect(True)
        self.configure(bg=APP_BG)
        w, h = 420, 180
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

        title = tk.Label(self, text="Organizador de Arquivos", fg=TEXT_PRIMARY, bg=APP_BG, font=("Segoe UI", 14, "bold"))
        title.pack(pady=16)
        subtitle = tk.Label(self, text="Preparando ambiente...", fg=TEXT_MUTED, bg=APP_BG, font=FONT_BASE)
        subtitle.pack(pady=6)
        if ttk is not None:
            pb = ttk.Progressbar(self, mode="determinate", length=320, style="Modern.Horizontal.TProgressbar")
        else:
            pb = tk.Canvas(self, width=320, height=12, bg=BORDER_COLOR, highlightthickness=0)
        pb.pack(pady=14)

        self._pb = pb
        self._progress = 0
        self.after(20, self._tick)

    def _tick(self):
        self._progress += 2
        if isinstance(self._pb, ttk.Progressbar):
            self._pb['value'] = self._progress
            self._pb.update_idletasks()
        else:
            # render simples
            self._pb.delete("all")
            fill = int(3.2 * self._progress)
            self._pb.create_rectangle(0, 0, fill, 12, fill=ACCENT_COLOR, width=0)
        if self._progress < 100:
            self.after(20, self._tick)
        else:
            self.destroy()

def run_gui() -> int:
    if tk is None:
        print("Tkinter não está disponível neste ambiente.")
        return 1
    # Splash com root temporário
    root = tk.Tk()
    root.withdraw()
    splash = SplashScreen(root)
    # Espera o splash terminar
    root.wait_window(splash)
    root.destroy()

    # Inicia app principal
    app = OrganizerGUI()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(run_gui())
