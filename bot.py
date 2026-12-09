import os
import re
import json
import asyncio
import random
import datetime
import discord
from typing import Optional
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv

# ==============================
# CARREGAMENTO DE VARIÁVEIS
# ==============================
load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
STAFF_ROLE_ID = int(os.getenv("STAFF_ROLE_ID", "0"))

ARQUIVO_WARN = "warnings.json"
ARQUIVO_DROPDOWNS = "dropdowns.json"
ARQUIVO_ENTRADA_SAIDA = "entrada_saida.json"
ARQUIVO_ECONOMIA = "economia.json"
ARQUIVO_CASAMENTOS = "casamentos.json"
ARQUIVO_DAILY = "daily.json"
ARQUIVO_AUTOROLE = "autorole.json"
ARQUIVO_APOSTA_BONUS = "aposta_bonus.json"

FOOTER = "Configurado por Baby (nyck)"
COR_SANGUE = discord.Color.from_rgb(180, 0, 0)

ADMIN_ECONOMIA_ID = 1325269142122659880
CARGO_CANDIDATO_ID = 1518334879715168348

# CANAIS
CANAL_ADVERTENCIA_ID = 1561741605747036313 # O ID da print 1 (advertências)
CANAL_PUNICAO_ID = 1560019587691581501     # O ID do quadrinho da vergonha

# CARGOS DE ADVERTÊNCIA
CARGO_ADV_1 = 1561742131725344778  # Mute 1 hora
CARGO_ADV_2 = 1561742285224411268  # Mute 1 dia
CARGO_ADV_3 = 1561742343307268268  # Mute 3 dias

# ==============================
# UTILS DE JSON ATÔMICO
# ==============================
def salvar_json_atomico(caminho: str, dados):
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=2, ensure_ascii=False)
    os.replace(tmp, caminho)

def carregar_json(caminho: str, default=None):
    if os.path.exists(caminho):
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[json] erro ao ler {caminho}: {e}")
    return default if default is not None else {}

# ==============================
# NÚMEROS POR EXTENSO
# ==============================
NUMEROS_JJ = [
    "UM", "DOIS", "TRÊS", "QUATRO", "CINCO",
    "SEIS", "SETE", "OITO", "NOVE", "DEZ",
    "ONZE", "DOZE", "TREZE", "QUATORZE", "QUINZE",
    "DEZESSEIS", "DEZESSETE", "DEZOITO", "DEZENOVE", "VINTE",
    "VINTE E UM", "VINTE E DOIS", "VINTE E TRÊS", "VINTE E QUATRO", "VINTE E CINCO",
    "VINTE E SEIS", "VINTE E SETE", "VINTE E OITO", "VINTE E NOVE", "TRINTA",
    "TRINTA E UM", "TRINTA E DOIS", "TRINTA E TRÊS", "TRINTA E QUATRO", "TRINTA E CINCO",
    "TRINTA E SEIS", "TRINTA E SETE", "TRINTA E OITO", "TRINTA E NOVE", "QUARENTA",
    "QUARENTA E UM", "QUARENTA E DOIS", "QUARENTA E TRÊS", "QUARENTA E QUATRO", "QUARENTA E CINCO",
    "QUARENTA E SEIS", "QUARENTA E SETE", "QUARENTA E OITO", "QUARENTA E NOVE", "CINQUENTA",
]

# ==============================
# 🏋️ SISTEMA DE JJ'S
# ==============================
JJ_SESSOES = {}

class JJView(discord.ui.View):
    def __init__(self, total_jjs: int, user_id: int, proximo: str):
        super().__init__(timeout=None)
        self.total_jjs = total_jjs
        self.user_id = user_id
        self.proximo = proximo

    @discord.ui.select(
        placeholder="Selecione o formato correto do JJ...",
        options=[
            discord.SelectOption(label="UM!", description="Formato correto: UM!", value="UM!"),
            discord.SelectOption(label="um!", description="Errado (minúsculo)", value="errado1"),
            discord.SelectOption(label="UM", description="Errado (sem exclamação)", value="errado2"),
        ]
    )
    async def select_callback(self, interaction: discord.Interaction, select: discord.ui.Select):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Este menu não é para você.", ephemeral=True)
            return
        if select.values[0] == "UM!":
            await interaction.response.send_message(
                f"✅ Correto! Continue enviando os JJ's no chat. Próximo: `{self.proximo}!`",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"❌ Incorreto! O formato padrão deve ser maiúsculo e com ponto de exclamação.\nPróximo: `{self.proximo}!`",
                ephemeral=True
            )

class JJSistema:
    @staticmethod
    async def processar_relatorio(message: discord.Message):
        if message.channel.id != CANAL_PUNICAO_ID:
            return

        conteudo = message.content

        match_jjs = re.search(r"Puni[çc][ãa]o\s*:?\s*(\d+)\s*JJ", conteudo, re.IGNORECASE)
        if not match_jjs:
            return

        total_jjs = int(match_jjs.group(1))
        if total_jjs > len(NUMEROS_JJ):
            try:
                await message.channel.send(
                    f"⚠️ O relatório pediu **{total_jjs} JJ's**, mas o máximo é **{len(NUMEROS_JJ)}**. Truncando."
                )
            except Exception:
                pass
            total_jjs = len(NUMEROS_JJ)

        guild = message.guild
        membros_alvo = []

        linhas = conteudo.split("\n")
        linha_punido = None
        for linha in linhas:
            if re.search(r"Punido\s*:", linha, re.IGNORECASE):
                linha_punido = linha
                break

        if not linha_punido:
            return

        match_mencao = re.search(r"<@&?(\d+)>", linha_punido)
        if match_mencao:
            alvo_id = int(match_mencao.group(1))
            membro = guild.get_member(alvo_id)
            if membro:
                membros_alvo = [membro]
            else:
                role = guild.get_role(alvo_id)
                if role:
                    membros_alvo = role.members

        if not membros_alvo:
            texto_punido = re.split(r"Punido\s*:", linha_punido, flags=re.IGNORECASE)[-1].strip()
            nome_procurado = texto_punido.replace("@", "").strip()
            if nome_procurado:
                for m in guild.members:
                    if (
                        nome_procurado.lower() in m.name.lower() or
                        (m.nick and nome_procurado.lower() in m.nick.lower()) or
                        nome_procurado.lower() in m.display_name.lower()
                    ):
                        membros_alvo = [m]
                        break

        if not membros_alvo:
            return

        for alvo in membros_alvo:
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                alvo: discord.PermissionOverwrite(read_messages=True, send_messages=True),
                guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
            }

            try:
                canal_jj = await guild.create_text_channel(
                    name=f"punicao-{alvo.name}",
                    overwrites=overwrites,
                    reason="Sistema automatizado de punição JJ"
                )
            except Exception as e:
                print(f"[JJ] erro ao criar canal: {e}")
                continue

            JJ_SESSOES[alvo.id] = {
                "canal_id": canal_jj.id,
                "total": total_jjs,
                "atual": 0
            }

            proximo = NUMEROS_JJ[0]
            embed = discord.Embed(
                title="🏋️ Painel de Punição — Jumping Jacks",
                description=(
                    f"Olá {alvo.mention},\n\n"
                    f"Você recebeu uma punição de **{total_jjs} JJ's**.\n"
                    f"Envie os números **em ordem e em português** no chat.\n\n"
                    f"▶️ **Comece por:** `{proximo}!`\n\n"
                    f"⚠️ **Atenção:**\n"
                    f"• Os números devem estar em **ordem correta** (UM!, DOIS!, TRÊS!...)\n"
                    f"• Formato obrigatório: **MAIÚSCULO + !** (Ex: `UM!`, `DOIS!`, `TRÊS!`)\n"
                    f"• Errar o número ou a ordem fará sua mensagem ser apagada!"
                ),
                color=COR_SANGUE
            )
            embed.set_footer(text=FOOTER)
            try:
                await canal_jj.send(embed=embed)
            except Exception as e:
                print(f"[JJ] erro ao enviar embed: {e}")

            try:
                await alvo.send("📣 Você recebeu uma punição de JJ's no servidor. Acesse o canal de punição!")
            except discord.Forbidden:
                pass

    @staticmethod
    async def monitorar_resposta(message: discord.Message):
        if message.author.bot:
            return

        user_id = message.author.id
        if user_id not in JJ_SESSOES:
            return

        sessao = JJ_SESSOES[user_id]
        if message.channel.id != sessao["canal_id"]:
            return

        texto = message.content.strip()
        padrao_valido = re.compile(r"^[A-ZÇÃÕÉÊÍÓÔÚ\s]+\!$")
        texto_sem_exclamacao = texto.rstrip("!")

        indice_esperado = sessao["atual"]
        if indice_esperado >= len(NUMEROS_JJ):
            return
        numero_esperado = NUMEROS_JJ[indice_esperado]

        formato_ok = bool(padrao_valido.match(texto))
        numero_ok = texto_sem_exclamacao.upper() == numero_esperado.upper()

        if not formato_ok or not numero_ok:
            try:
                await message.delete()
            except Exception:
                pass

            proximo = NUMEROS_JJ[indice_esperado]
            view = JJView(sessao["total"], user_id, proximo)

            if not formato_ok:
                motivo = "❌ Formato incorreto! Use maiúsculo com `!` no final."
            else:
                motivo = f"❌ Número errado ou fora de ordem! O esperado era `{numero_esperado}!`."

            embed = discord.Embed(
                title="❌ Erro no JJ!",
                description=(
                    f"{motivo}\n\n"
                    f"▶️ **Próximo número:** `{proximo}!`\n"
                    f"Progresso: `{sessao['atual']}/{sessao['total']}`"
                ),
                color=discord.Color.red()
            )
            msg_aviso = await message.channel.send(embed=embed, view=view)

            await asyncio.sleep(5)
            try:
                await msg_aviso.delete()
            except Exception:
                pass
            return

        sessao["atual"] += 1
        restantes = sessao["total"] - sessao["atual"]

        if restantes > 0:
            proximo = NUMEROS_JJ[sessao["atual"]]
            await message.channel.send(
                f"✅ (`{sessao['atual']}/{sessao['total']}`) Restam {restantes} JJ's. Próximo: `{proximo}!`",
                delete_after=5
            )
        else:
            await message.add_reaction("✅")
            concluido_embed = discord.Embed(
                title="🎉 Punição Concluída!",
                description="Você concluiu todos os seus Jumping Jacks com sucesso. Este canal será fechado em breve.",
                color=discord.Color.green()
            )
            await message.channel.send(embed=concluido_embed)

            try:
                await message.author.send("⭐️ Você terminou sua punição de JJ's!")
            except discord.Forbidden:
                pass

            del JJ_SESSOES[user_id]

            await asyncio.sleep(10)
            try:
                await message.channel.delete(reason="Punição concluída com sucesso.")
            except Exception:
                pass

# ==============================
# 💰 FUNÇÕES DE ECONOMIA
# ==============================
def carregar_economia(): return carregar_json(ARQUIVO_ECONOMIA)
def salvar_economia(dados): salvar_json_atomico(ARQUIVO_ECONOMIA, dados)

def get_saldo(user_id: int) -> int:
    return carregar_economia().get(str(user_id), 0)

def set_saldo(user_id: int, valor: int):
    dados = carregar_economia()
    dados[str(user_id)] = max(0, valor)
    salvar_economia(dados)

def add_saldo(user_id: int, valor: int):
    set_saldo(user_id, get_saldo(user_id) + valor)

def carregar_casamentos(): return carregar_json(ARQUIVO_CASAMENTOS)
def salvar_casamentos(dados): salvar_json_atomico(ARQUIVO_CASAMENTOS, dados)

def carregar_daily(): return carregar_json(ARQUIVO_DAILY)
def salvar_daily(dados): salvar_json_atomico(ARQUIVO_DAILY, dados)

def carregar_aposta_bonus(): return carregar_json(ARQUIVO_APOSTA_BONUS)
def salvar_aposta_bonus(dados): salvar_json_atomico(ARQUIVO_APOSTA_BONUS, dados)

# ==============================
# 🏷️ AUTOROLE — CANDIDATO
# ==============================
def carregar_autorole(): return carregar_json(ARQUIVO_AUTOROLE)
def salvar_autorole(dados): salvar_json_atomico(ARQUIVO_AUTOROLE, dados)

def tem_cargo_maior_que(guild: discord.Guild, cargo_alvo_id: int, membro: discord.Member) -> bool:
    alvo = guild.get_role(cargo_alvo_id)
    if not alvo:
        return False
    for r in membro.roles:
        if r.id in (guild.default_role.id, cargo_alvo_id):
            continue
        if r.position > alvo.position:
            return True
    return False

async def aplicar_autorole_candidato(membro: discord.Member, origem: str = "primeira_mensagem"):
    guild = membro.guild
    if membro.bot:
        return
    cargo = guild.get_role(CARGO_CANDIDATO_ID)
    if not cargo:
        return

    if tem_cargo_maior_que(guild, CARGO_CANDIDATO_ID, membro):
        if cargo in membro.roles:
            try:
                await membro.remove_roles(cargo, reason=f"Autorole ({origem}): recebeu cargo maior")
                print(f"[autorole] {membro} | removido Candidato ({origem})")
            except discord.Forbidden:
                print(f"[autorole] sem permissão para remover Candidato de {membro}")
        return

    if cargo not in membro.roles:
        try:
            await membro.add_roles(cargo, reason=f"Autorole ({origem})")
            print(f"[autorole] {membro} | + Candidato ({origem})")
        except discord.Forbidden:
            print(f"[autorole] sem permissão para dar Candidato a {membro}")

# ==============================
# 📋 DADOS DOS PERCURSOS
# ==============================
PERCURSOS = {
    "1º Percurso — Balamentos": {
        "Praças": {"tempo": "45 segundos", "nota": "—"},
        "Graduados": {"tempo": "40 segundos", "nota": "—"},
    },
    "2º Percurso — Torre": {
        "Recruta": {"tempo": "25 segundos", "nota": "5,0 pontos"},
        "Soldado": {"tempo": "20 segundos", "nota": "5,5 pontos"},
        "Terceiro-Sargento": {"tempo": "16 segundos", "nota": "6,0 pontos"},
        "Segundo-Sargento": {"tempo": "14 segundos", "nota": "6,5 pontos"},
        "Primeiro-Sargento": {"tempo": "12 segundos", "nota": "6,5 pontos"},
    },
    "3º Percurso — Torre 2.0": {
        "Recruta": {"tempo": "30 segundos", "nota": "5,0 pontos"},
        "Soldado": {"tempo": "25 segundos", "nota": "5,5 pontos"},
        "Terceiro-Sargento": {"tempo": "18 segundos", "nota": "6,0 pontos"},
        "Segundo-Sargento": {"tempo": "16 segundos", "nota": "6,5 pontos"},
        "Primeiro-Sargento": {"tempo": "14 segundos", "nota": "6,5 pontos"},
    },
    "4º Percurso": {
        "Recruta": {"tempo": "35 segundos", "nota": "5,0 pontos"},
        "Soldado": {"tempo": "30 segundos", "nota": "5,5 pontos"},
    },
    "Percurso de Graduados": {
        "Graduados": {"tempo": "45 segundos", "nota": "—"},
    },
}

NOTAS_APROVACAO = {
    "Recruta": "5,0 pontos",
    "Soldado": "5,5 pontos",
    "Terceiro-Sargento": "6,0 pontos",
    "Segundo-Sargento": "6,5 pontos",
    "Primeiro-Sargento": "6,5 pontos",
}

CAPACITACAO = {
    "Graduados 「🎓」": [
        {"cargo": "Subtenente", "dias": "6 dias", "detalhe": "22 relatórios de recrutamentos registrados"},
        {"cargo": "Primeiro-Sargento", "dias": "5 dias", "detalhe": "18 relatórios de recrutamentos registrados"},
        {"cargo": "Segundo-Sargento", "dias": "4 dias", "detalhe": "15 relatórios de recrutamentos registrados"},
        {"cargo": "Terceiro-Sargento", "dias": "3 dias", "detalhe": "8 relatórios de recrutamentos registrados"},
    ],
    "Praças 「🇧🇷」": [
        {"cargo": "Cabo", "dias": "2 dias", "detalhe": "5 relatórios de recrutamentos registrados + ESA"},
        {"cargo": "Soldado", "dias": "1 dia", "detalhe": ""},
        {"cargo": "Recruta", "dias": "N/A", "detalhe": ""},
    ],
}

def formatar_linha_cp(item):
    texto = f"▪️ **{item['cargo']}** = {item['dias']}"
    if item["detalhe"]:
        texto += f" ({item['detalhe']})"
    return texto

HIERARQUIA = {
    "[GOV] Governo Federal「🔰」": ["[Pres] Presidente", "[V-Pres] Vice-Presidente"],
    "[ACE] Alto Comando do Exército「💫」": ["[Cmt] Comandante", "[SCmt] Subcomandante"],
    "[OFGE] Oficiais Generais「✨」": [
        "[Gen Ex] General-de-Exército",
        "[Gen Div] General-de-Divisão",
        "[Gen Bda] General-de-Brigada",
    ],
    "[OFSP] Oficiais Superiores「⚔️」": ["[Cel] Coronel", "[TenCel] Tenente-Coronel", "[Maj] Major"],
    "[OFIT] Oficiais Intermediários「🛡️」": ["[Cap] Capitão"],
    "[OFSB] Oficiais Subalternos「🗡️」": [
        "[1º Ten] Primeiro-Tenente",
        "[2º Ten] Segundo-Tenente",
        "[Asp] Aspirante-a-Oficial",
    ],
    "[GD] Graduados「🎓」": [
        "[ST] Subtenente",
        "[1º Sgt] Primeiro-Sargento",
        "[2º Sgt] Segundo-Sargento",
        "[3º Sgt] Terceiro-Sargento",
    ],
    "[PR] Praças「🇧🇷」": ["[Cb] Cabo", "[Sd] Soldado", "[Rcr] Recruta"],
}

def montar_texto_hierarquia():
    blocos = []
    for grupo, cargos in HIERARQUIA.items():
        blocos.append(f"**| {grupo} |**\n" + "\n".join(cargos))
    return "\n\n".join(blocos)

REQUISITOS = {
    "BFEr": {
        "patente": "Rubro 1",
        "requisitos": [
            "Ser ótimo em PVP (combate)",
            "Responsabilidade",
            "Gramática",
            "Disponibilidade",
            "Ter liderança e estratégia nas raids",
        ],
        "extras": {
            "⚠️ Observação": [
                "Necessário ter comprovação de terrorismo (vídeo raidando) para avaliar se o candidato está apto para adentrar ao BFEr.",
            ],
        },
    },
    "CIR": {
        "patente": "Rubro 1",
        "requisitos": [
            "Ter no mínimo 1 semana (7 dias) de carreira na OR e ter relevância na organização",
            "Possuir pelo menos 01 (um) exílio permanente no EB",
            "Manter boa postura e comportamento",
            "Saber lidar com situações de pressão psicológica",
            "Respeitar superiores, regras e a hierarquia",
            "Demonstrar disciplina e responsabilidade",
        ],
        "extras": {
            "📝 Conduta durante o formulário": [
                "Todas as respostas deverão ser feitas com suas próprias palavras",
                "Plágio e uso de IA serão facilmente detectados",
                "O uso de IA ou cópia de respostas poderá resultar em Black List",
                "Mantenha postura e respeito durante todo o processo",
                "O descumprimento das regras poderá resultar na anulação do formulário",
            ],
        },
    },
    "ACR": {
        "patente": "Candidato a Rubro ou superior",
        "requisitos": [
            "Ser útil, visando ampliar a atuação da ACR",
            "Manter organização, postura e conduta adequada",
            "Demonstrar disponibilidade no dia a dia",
            "Conta do Discord com, no mínimo, três meses completos de criação (caso esse requisito esteja faltando, a candidatura será retirada na hora)",
        ],
        "extras": {
            "⚠️ Observações": [
                "Faça o formulário com atenção e deixe todas as respostas claras",
                "Fale o que sabe sobre os Órgãos do EB do Apex em suas perguntas correspondentes",
                "Caso não tenha disponibilidade, nem faça o formulário",
                "Em nenhum momento é permitido falar sobre o formulário ou vazá-lo: quem fizer isso entrará na Black List da ACR e será expulso da Ordem Rubra",
            ],
        },
    },
}

def formatar_lista_req(itens):
    return "\n".join(f"▪️ {item}" for item in itens)

LEMA_TEXTO = (
    "A cada alvorada, eis que o Sol se ergue, majestoso e tingido de carmesim, "
    "proclamando a sentença inexorável contra os corruptos e os agressores. "
    "Pois de sua luz emana o juízo, e sob seu fulgor, nenhuma injustiça permanecerá impune."
)
LEMA_GRITO = "VIDA LONGA ORDEM RUBRA!"

REGULAMENTACAO_DADOS = {
    "Geral e Introdução": {
        "titulo": "⚖️ Regulamentação — Diretrizes Gerais",
        "texto": """O Tribunal Superior Eleitoral, na sua atribuição de estabelecer as condições de elegibilidade para os cargos de Presidente e Vice-Presidente da República, regula essas prerrogativas através da meticulosa observância e aderência aos requisitos consignados na legislação eleitoral vigente.""",
    },
    "Presidente": {
        "titulo": "🎖️ Requisitos — Presidente",
        "texto": """Para se candidatar à presidência, o postulante deve:
▪️ Possuir a graduação de **Subtenente**.
▪️ Mínimo de **dois meses** de efetivo exercício no posto.
▪️ Apresentar ficha funcional limpa.
▪️ Tempo mínimo de **oito meses** desde o primeiro recrutamento.""",
    },
    "Vice-Presidente": {
        "titulo": "🎖️ Requisitos — Vice-Presidente",
        "texto": """Para o cargo de Vice-Presidente, o postulante deve:
▪️ Possuir, no mínimo, a patente de **Cabo**.
▪️ Apresentar ficha funcional limpa.
▪️ Tempo mínimo de **quatro meses** desde o primeiro recrutamento.""",
    },
}

ORDEM_UNIDA = {
    "Introdução": {
        "titulo": "Manual de Ordem Unida",
        "texto": "O objetivo deste documento é instruir, orientar e padronizar a execução da ordem unida.",
    },
    "Parte 1 — Objetivo da Ordem Unida": {
        "titulo": "Parte 1 — Objetivo da Ordem Unida",
        "texto": """**FUNDAMENTOS, COMANDOS E APLICAÇÕES**
A Ordem Unida padroniza a apresentação, o deslocamento e a organização dos militares em conjunto.""",
    },
    "Parte 2 — Tipos de Comandos": {
        "titulo": "Parte 2 — Tipos de Comandos",
        "texto": "Os comandos dividem-se em vozes de comando e comandos propriamente ditos.",
    },
    "Parte 3 — Comandos de Postura": {
        "titulo": "Parte 3 — Comandos de Postura",
        "texto": """**COMANDOS BÁSICOS DE POSTURA**
**"Atenção"** — alerta o grupamento.
**"Sentido"** — postura ereta e imóvel.
**"Descansar"** — posição de descanso.
**"À vontade"** — maior liberdade de movimento.""",
    },
    "Parte 4 — Comandos de Marcha": {
        "titulo": "Parte 4 — Comandos de Marcha",
        "texto": "Três tipos: **ordinário**, **acelerado** e **sem cadência**.",
    },
    "Parte 5 — Alteração de Dispositivo": {
        "titulo": "Parte 5 — Alteração de Dispositivo",
        "texto": '**"Fora de forma"** — exclusivo para alterações de dispositivo.',
    },
    "Parte 6 — Comandos de Apresentação": {
        "titulo": "Parte 6 — Comandos de Apresentação",
        "texto": "Sequência padrão de apresentação do grupamento ao superior.",
    },
    "Parte 7 — Observações Gerais": {
        "titulo": "Parte 7 — Observações Gerais",
        "texto": "Todos os comandos devem ser: **claros**, **firmes** e **audíveis**.",
    },
    "Parte 8 — Perguntas Frequentes (FAQ)": {
        "titulo": "Parte 8 — FAQ",
        "texto": "Dúvidas frequentes sobre Ordem Unida.",
    },
}

MANUAL_CABO_DADOS = {
    "Introdução e Pontuação": {"titulo": "📘 Manual do Cabo — Introdução e Pontuação", "texto": "Bem-vindos, Cabos!"},
    "Passo 1 ao 4: Preparação e Checagem": {"titulo": "📘 Manual do Cabo — Passos 1 ao 4", "texto": "Organize a fila e valide os civis."},
    "Passo 5 ao 8: Detector, Instruções e Marcha": {"titulo": "📘 Manual do Cabo — Passos 5 ao 8", "texto": "Passe os civis pelo detector e aplique as instruções."},
    "Passo 9 ao 13: Práticas e Parkour": {"titulo": "📘 Manual do Cabo — Passos 9 ao 13", "texto": "Aplique comandos falsos, JJ's e parkour."},
    "Passo 14 ao 17: Volver, Gramática e Notas": {"titulo": "📘 Manual do Cabo — Passos 14 ao 17", "texto": "Aplique Volver, Gramática e valide notas."},
    "Passo 18 ao 22: Resultados e Relatório": {"titulo": "📘 Manual do Cabo — Passos 18 ao 22", "texto": "Comunique resultados e publique o relatório."},
    "Passo 23: Aprovação na Comunidade": {"titulo": "📘 Manual do Cabo — Passo 23", "texto": "Aprove os civis no Roblox."},
    "Regras e Promoção de Patente": {"titulo": "📘 Manual do Cabo — Regras e Promoção", "texto": "Regras disciplinares e diretrizes de promoção."},
}

MANUAL_RECRUTA_DADOS = {
    "Introdução": {"titulo": "📘 Manual do Recruta — Introdução", "texto": "Bem-vindo ao Exército Brasileiro!"},
    "Como se Verificar?": {"titulo": "📘 Manual do Recruta — Como se Verificar?", "texto": "Siga os passos para se verificar no Discord."},
    "Como Subir de Patente?": {"titulo": "📘 Manual do Recruta — Como Subir de Patente?", "texto": "Formulários e treinamentos."},
    "Advertências e Punições": {"titulo": "📘 Manual do Recruta — Advertências e Punições", "texto": "Artigos e penalidades."},
    "Sua Função como Recruta": {"titulo": "📘 Manual do Recruta — Sua Função", "texto": "Segurança, disciplina e auxílio."},
    "Capacitação de Patente (CP)": {"titulo": "📘 Manual do Recruta — Capacitação de Patente", "texto": "Tempo e relatórios necessários."},
    "Cursos": {"titulo": "📘 Manual do Recruta — Cursos", "texto": "CFAP disponível para Recrutas."},
    "Denúncias": {"titulo": "📘 Manual do Recruta — Denúncias", "texto": "Tíquetes, privado SGEx, Blox.Report."},
    "Conduta e Vestimenta": {"titulo": "📘 Manual do Recruta — Conduta e Vestimenta", "texto": "Postura e vestimenta militar."},
}

HISTORICO_PRESIDENCIAL_DADOS = {
    "Lista Completa": {
        "titulo": "🗳️ Histórico Presidencial — Lista Completa",
        "texto": """**1ª Eleição:** xPlayDarkOFCx + XTheGeovaManX — 26/03/2023
**2ª Eleição:** xPlayDarkOFCx + 64x99s — 26/11/2023
**3ª Eleição:** IFelipe_GT3I + Naremató — 26/07/2024
**4ª Eleição:** ProGamers2k23 + GiihRamos — 26/03/2025
**5ª Eleição:** ivan4015 + Mary091314 — 26/11/2025
**6ª Eleição:** vZeddy + xPlayDarkOFCx — 26/07/2026""",
    },
    "Últimas Eleições": {
        "titulo": "🗳️ Histórico Presidencial — Últimas Eleições",
        "texto": """**4ª Eleição:** ProGamers2k23 + GiihRamos — 26/03/2025
**5ª Eleição:** ivan4015 + Mary091314 — 26/11/2025
**6ª Eleição:** vZeddy + xPlayDarkOFCx — 26/07/2026""",
    },
}

PRONOMES_DADOS = {
    "Geral e Hierarquia": {"titulo": "🏷️ Pronomes — Geral e Hierarquia", "texto": "Patente, Posto e Graduação."},
    "Autoridades e Oficiais Generais": {"titulo": "🏷️ Pronomes — Autoridades e Oficiais Generais", "texto": "Governo Federal, ACE e Generais."},
    "Oficiais e Praças": {"titulo": "🏷️ Pronomes — Oficiais e Praças", "texto": "Superiores, Intermediários, Subalternos, Graduados e Praças."},
    "Divisões/Unidades Administrativas": {"titulo": "🏷️ Pronomes — Divisões/Unidades Administrativas", "texto": "CIE e unidades administrativas."},
    "Divisões Operacionais": {"titulo": "🏷️ Pronomes — Divisões Operacionais", "texto": "BPE, BFEsp, BAC e COpEsp."},
    "Subdivisões": {"titulo": "🏷️ Pronomes — Subdivisões", "texto": "STM e SGEx."},
    "Cursos": {"titulo": "🏷️ Pronomes — Cursos", "texto": "ESA, CFAP, ERP, CLEA, CIOU e EsPCEx."},
    "Setores": {"titulo": "🏷️ Pronomes — Setores", "texto": "SCI e Investidores."},
}

NORMAS_DADOS = {
    "Introdução": {"titulo": "🗂️ Normas e Procedimentos — Introdução", "texto": "SGEx — tíquetes: https://discord.com/invite/fsc24A6X5a"},
    "Artigo 37 (Relacionamentos)": {"titulo": "🗂️ Normas — Artigo 37", "texto": "Política de relacionamentos dentro da instituição."},
    "Mudança de Nome (Roblox)": {"titulo": "🗂️ Normas — Mudança de Nome (Roblox)", "texto": "Solicite via tíquete."},
    "Troca de Conta (Discord)": {"titulo": "🗂️ Normas — Troca de Conta (Discord)", "texto": "Solicite via tíquete."},
    "Troca de Conta (Roblox)": {"titulo": "🗂️ Normas — Troca de Conta (Roblox)", "texto": "Solicite via tíquete."},
    "Afastamento Militar": {"titulo": "🗂️ Normas — Afastamento Militar", "texto": "Mínimo 15 dias, máximo 60 dias."},
    "Requerimento de Influenciador": {"titulo": "🗂️ Normas — Requerimento de Influenciador", "texto": "YouTube/Twitch — solicite via tíquete."},
    "Transparência e Disposições Finais": {"titulo": "🗂️ Normas — Transparência e Disposições Finais", "texto": "Análise por SGEx, ACE e Governo Federal."},
}

TAREFAS_DADOS = {
    "Divisões Administrativas": {"titulo": "📋 Tarefas — Divisões Administrativas", "texto": "CIE e BPE."},
    "Divisões Operacionais": {"titulo": "📋 Tarefas — Divisões Operacionais", "texto": "BFE e BAC."},
    "Especialização": {"titulo": "📋 Tarefas — Especialização", "texto": "COpEsp."},
    "Subdivisões": {"titulo": "📋 Tarefas — Subdivisões", "texto": "STM e SGEx."},
    "Cursos": {"titulo": "📋 Tarefas — Cursos", "texto": "ESA, CFAP, ERP, CIOU e EsPCEx."},
    "Funções": {"titulo": "📋 Tarefas — Funções", "texto": "Investidores e SCI."},
    "Instâncias": {"titulo": "📋 Tarefas — Instâncias", "texto": "1ª STM, 2ª ACE/EME, 3ª GOV/STF."},
}

VEDACAO_DADOS = {
    "Introdução e Créditos": {"titulo": "🚫 Vedação — Introdução e Créditos", "texto": "Vedação de Acesso e Critérios de Banimento."},
    "Capítulo I — Disposições Gerais": {"titulo": "🚫 Vedação — Capítulo I", "texto": "Vedação, exceções e procedimentos de revisão."},
    "Capítulo II — Critérios Disciplinares": {"titulo": "🚫 Vedação — Capítulo II", "texto": "Tipificação e progressão das penalidades."},
    "Capítulo III — Procedimentos": {"titulo": "🚫 Vedação — Capítulo III", "texto": "Abertura de ocorrências e evidências."},
    "Capítulo IV — Direitos e Sanções": {"titulo": "🚫 Vedação — Capítulo IV", "texto": "Classificação, agravantes e uniformidade."},
}

def embed_info(titulo: str, descricao: str, cor: discord.Color = COR_SANGUE):
    embed = discord.Embed(
        title=titulo, description=descricao, color=COR_SANGUE,
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    return embed

# ==============================
# SISTEMA DE WARNINGS
# ==============================
def carregar_warnings(): return carregar_json(ARQUIVO_WARN)
def salvar_warnings(dados): salvar_json_atomico(ARQUIVO_WARN, dados)

# ==============================
# SISTEMA DE DROPDOWNS
# ==============================
def carregar_dropdowns(): return carregar_json(ARQUIVO_DROPDOWNS)
def salvar_dropdowns(dados): salvar_json_atomico(ARQUIVO_DROPDOWNS, dados)

def gerar_id_dropdown():
    import uuid
    return f"dd_{uuid.uuid4().hex[:12]}"

# ==============================
# SISTEMA DE ENTRADA / SAÍDA
# ==============================
def carregar_entrada_saida(): return carregar_json(ARQUIVO_ENTRADA_SAIDA)
def salvar_entrada_saida(dados): salvar_json_atomico(ARQUIVO_ENTRADA_SAIDA, dados)

# ==============================
# CLASSES DE DROPDOWN
# ==============================
class CustomDropdown(discord.ui.Select):
    def __init__(self, custom_id: str, placeholder: str, opcoes: list):
        options = []
        for op in opcoes:
            options.append(
                discord.SelectOption(
                    label=op["label"], value=op["value"],
                    description=op.get("description") or None,
                    emoji=op.get("emoji") or None,
                )
            )
        super().__init__(placeholder=placeholder, min_values=1, max_values=1, options=options, custom_id=custom_id)

    async def callback(self, interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("❌ Este dropdown só funciona em servidores.", ephemeral=True)
            return

        dados = carregar_dropdowns()
        config = dados.get(self.custom_id)
        if not config:
            await interaction.response.send_message("❌ Este dropdown não está mais configurado.", ephemeral=True)
            return

        escolha = self.values[0]
        opcao = next((o for o in config["opcoes"] if o["value"] == escolha), None)
        if not opcao:
            await interaction.response.send_message("❌ Opção inválida.", ephemeral=True)
            return

        cargos_ids = opcao.get("cargos", [])
        cargos_dados, cargos_falha = [], []
        for cid in cargos_ids:
            try: rid = int(cid)
            except (ValueError, TypeError):
                cargos_falha.append(f"ID inválido: {cid}")
                continue
            role = interaction.guild.get_role(rid)
            if role:
                try:
                    await interaction.user.add_roles(role, reason="Dropdown de verificação")
                    cargos_dados.append(role.mention)
                except discord.Forbidden:
                    cargos_falha.append(role.name)
            else:
                cargos_falha.append(f"ID {cid}")

        cor = discord.Color(int(config.get("cor", 0xB40000)))
        embed = discord.Embed(
            title=f"✅ {opcao['label']}",
            description=(
                f"Você escolheu **{opcao['label']}**.\n\n"
                + (f"**Cargos recebidos:** {', '.join(cargos_dados)}" if cargos_dados else "")
                + (f"\n**Falha ao dar:** {', '.join(cargos_falha)}" if cargos_falha else "")
            ),
            color=cor, timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.response.send_message(embed=embed, ephemeral=True)


def construir_embed_dropdown(config: dict) -> discord.Embed:
    embed = discord.Embed(
        title=config["titulo"], description=config["descricao"] or "_Sem descrição_",
        color=discord.Color(int(config["cor"])),
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    return embed


def construir_view_dropdown(cid: str, config: dict) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    if config.get("opcoes"):
        view.add_item(CustomDropdown(cid, config["placeholder"], config["opcoes"]))
    return view

# ==============================
# CONFIGURAÇÃO DO BOT
# ==============================
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

# ==============================
# VIEWS DOS MENUS
# ==============================
def make_select_view(custom_id, dados_dict, placeholder, emoji, timeout=None):
    class DynamicSelect(discord.ui.Select):
        def __init__(self):
            options = [discord.SelectOption(label=nome, emoji=emoji, description="Ver conteúdo") for nome in dados_dict.keys()]
            super().__init__(placeholder=placeholder, min_values=1, max_values=1, options=options, custom_id=custom_id)

        async def callback(self, interaction: discord.Interaction):
            parte = self.values[0]
            info = dados_dict[parte]
            embed = discord.Embed(
                title=info["titulo"], description=info["texto"],
                color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
            )
            embed.set_footer(text=FOOTER)
            await interaction.response.send_message(embed=embed, ephemeral=True)

    class DynamicView(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=timeout)
            self.add_item(DynamicSelect())

    return DynamicView


class PercursoSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=nome, emoji="🏁", description="Ver cargos e tempos") for nome in PERCURSOS.keys()]
        super().__init__(placeholder="Escolha um percurso...", min_values=1, max_values=1, options=options, custom_id="menu_percurso")

    async def callback(self, interaction: discord.Interaction):
        percurso_escolhido = self.values[0]
        cargos = PERCURSOS[percurso_escolhido]
        embed = discord.Embed(title=f"🏁 {percurso_escolhido}", color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc))
        for cargo, info in cargos.items():
            embed.add_field(name=f"▪️ {cargo}", value=f"⏱️ **Tempo:** {info['tempo']}\n🎯 **Nota mínima:** {info['nota']}", inline=False)
        embed.set_footer(text=FOOTER)
        await interaction.response.send_message(embed=embed, ephemeral=True)


class PercursoView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(PercursoSelect())


RegulamentacaoView = make_select_view("menu_regulamentacao", REGULAMENTACAO_DADOS, "Escolha uma categoria...", "⚖️")
OrdemUnidaView = make_select_view("menu_ordem_unida", ORDEM_UNIDA, "Escolha uma parte do manual...", "🪖")


class RequisitosSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=nome, emoji="📌", description="Ver patente e requisitos") for nome in REQUISITOS.keys()]
        super().__init__(placeholder="Escolha um órgão...", min_values=1, max_values=1, options=options, custom_id="menu_requisitos")

    async def callback(self, interaction: discord.Interaction):
        orgao = self.values[0]
        info = REQUISITOS[orgao]
        embed = discord.Embed(title=f"📌 Requisitos — {orgao}", color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc))
        embed.add_field(name="🎖️ Patente necessária", value=info["patente"], inline=False)
        embed.add_field(name="✅ Requisitos", value=formatar_lista_req(info["requisitos"]), inline=False)
        for titulo, itens in info.get("extras", {}).items():
            embed.add_field(name=titulo, value=formatar_lista_req(itens), inline=False)
        embed.set_footer(text=FOOTER)
        await interaction.response.send_message(embed=embed, ephemeral=True)


class RequisitosView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(RequisitosSelect())


ManualCaboView = make_select_view("menu_manual_cabo", MANUAL_CABO_DADOS, "Escolha uma parte do Manual do Cabo...", "📘")
ManualRecrutaView = make_select_view("menu_manual_recruta", MANUAL_RECRUTA_DADOS, "Escolha uma parte do Manual do Recruta...", "📘")
HistoricoPresidencialView = make_select_view("menu_historico_presidencial", HISTORICO_PRESIDENCIAL_DADOS, "Escolha uma opção...", "🗳️")
PronomesView = make_select_view("menu_pronomes", PRONOMES_DADOS, "Escolha uma categoria de pronomes...", "🏷️")
NormasView = make_select_view("menu_normas", NORMAS_DADOS, "Escolha uma categoria de normas...", "🗂️")
TarefasView = make_select_view("menu_tarefas", TAREFAS_DADOS, "Escolha uma categoria de tarefas...", "📋")
VedacaoView = make_select_view("menu_vedacao", VEDACAO_DADOS, "Escolha uma parte da Vedação...", "🚫")

# ==============================
# SETUP HOOK
# ==============================
@bot.event
async def setup_hook():
    bot.add_view(PercursoView())
    bot.add_view(RegulamentacaoView())
    bot.add_view(OrdemUnidaView())
    bot.add_view(RequisitosView())
    bot.add_view(ManualCaboView())
    bot.add_view(ManualRecrutaView())
    bot.add_view(HistoricoPresidencialView())
    bot.add_view(PronomesView())
    bot.add_view(NormasView())
    bot.add_view(TarefasView())
    bot.add_view(VedacaoView())

    dados = carregar_dropdowns()
    for cid, config in dados.items():
        try:
            view = construir_view_dropdown(cid, config)
            if len(view.children) > 0:
                bot.add_view(view)
            print(f"✅ Dropdown persistente registrado: {cid}")
        except Exception as e:
            print(f"❌ Erro ao registrar dropdown {cid}: {e}")

    try:
        synced = await bot.tree.sync()
        print(f"✅ {len(synced)} comandos slash sincronizados.")
    except Exception as e:
        print(f"❌ Erro ao sincronizar slash commands: {e}")

# ==============================
# EVENTOS
# ==============================
@bot.event
async def on_ready():
    print(f"🤖 Bot online como {bot.user}")
    await bot.change_presence(activity=discord.Game(name="**VIDA LONGA ORDEM RUBRA!**"))


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        await bot.process_commands(message)
        return

    await bot.process_commands(message)

    try:
        if message.guild:
            cargo_cand = message.guild.get_role(CARGO_CANDIDATO_ID)
            if cargo_cand:
                tem_cand = cargo_cand in message.author.roles
                tem_maior = tem_cargo_maior_que(message.guild, CARGO_CANDIDATO_ID, message.author)
                if (tem_cand and tem_maior) or (not tem_cand and not tem_maior):
                    await aplicar_autorole_candidato(message.author, origem="primeira_mensagem")
    except Exception as e:
        print(f"[on_message/autorole] {e}")

    for fn in (JJSistema.processar_relatorio, JJSistema.monitorar_resposta):
        try:
            await fn(message)
        except Exception as e:
            print(f"[on_message] erro em {fn.__name__}: {e}")


@bot.event
async def on_member_update(before: discord.Member, after: discord.Member):
    if after.bot:
        return
    cargo_cand = after.guild.get_role(CARGO_CANDIDATO_ID)
    if not cargo_cand:
        return
    if cargo_cand not in after.roles:
        return
    if tem_cargo_maior_que(after.guild, CARGO_CANDIDATO_ID, after):
        try:
            await after.remove_roles(cargo_cand, reason="Autorole: recebeu cargo maior")
            print(f"[autorole/on_member_update] {after} | removido Candidato")
        except discord.Forbidden:
            print(f"[autorole/on_member_update] sem permissão para remover Candidato de {after}")


@bot.event
async def on_member_join(member: discord.Member):
    dados = carregar_entrada_saida()
    guild_id = str(member.guild.id)
    config = dados.get(guild_id, {})
    canal_id = config.get("canal_entrada")
    if not canal_id: return
    canal = member.guild.get_channel(canal_id)
    if not canal: return
    embed = discord.Embed(
        title="🎉 Bem-vindo(a)!", description=f"Que bom te ver {member.mention}",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_image(url=member.display_avatar.url)
    embed.set_footer(text=FOOTER)
    try: await canal.send(embed=embed)
    except Exception: pass


@bot.event
async def on_member_remove(member: discord.Member):
    if member.id in JJ_SESSOES:
        sessao = JJ_SESSOES.pop(member.id)
        try:
            canal = member.guild.get_channel(sessao["canal_id"])
            if canal: await canal.delete(reason="Membro saiu do servidor")
        except Exception:
            pass

    dados = carregar_entrada_saida()
    guild_id = str(member.guild.id)
    config = dados.get(guild_id, {})
    canal_id = config.get("canal_saida")
    if not canal_id: return
    canal = member.guild.get_channel(canal_id)
    if not canal: return
    embed = discord.Embed(
        title="😡 Até nunca mais!", description=f"Vai mas não volta {member.mention} 😡",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_image(url=member.display_avatar.url)
    embed.set_footer(text=FOOTER)
    try: await canal.send(embed=embed)
    except Exception: pass

# ==============================
# VERIFICAÇÃO DE STAFF
# ==============================
def is_staff():
    async def predicate(interaction: discord.Interaction):
        if interaction.guild is None:
            return False
        if interaction.user.guild_permissions.administrator:
            return True
        role = interaction.guild.get_role(STAFF_ROLE_ID)
        if role and role in interaction.user.roles:
            return True
        return False
    return app_commands.check(predicate)

# ==============================
# COMANDOS DE CONSULTA
# ==============================
@bot.tree.command(name="percurso", description="Consulta tempos e notas mínimas dos percursos")
async def percurso(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📋 Tabela de Percursos",
        description="Escolha um percurso no menu abaixo.\n\n" + "\n".join(f"🏁 {nome}" for nome in PERCURSOS.keys()),
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=PercursoView())


@bot.tree.command(name="regulamentacao", description="Consulta as regras de elegibilidade para Presidente e Vice")
async def regulamentacao(interaction: discord.Interaction):
    embed = discord.Embed(
        title="⚖️ Regulamentação de Elegibilidade", description="Escolha uma categoria no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=RegulamentacaoView())


@bot.tree.command(name="tarefas", description="Consulta as Tarefas, Funções e Explicações")
async def tarefas(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📋 Tarefas, Funções e Explicações", description="Escolha uma categoria no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=TarefasView())


@bot.tree.command(name="cfap", description="Exibe os links das aulas do CFAP")
async def cfap(interaction: discord.Interaction):
    embed = embed_info(
        "🎓 Aulas do CFAP",
        "▪️ **CFAP Aula 1:**\n🔗 **[CLIQUE AQUI PARA ACESSAR](https://view.genially.com/6871cc992634eb8684507438/presentation-cfap-1degreeaula)**",
    )
    await interaction.response.send_message(embed=embed)


ordem = app_commands.Group(name="ordem", description="Consultas da Ordem Rubra")

@ordem.command(name="unida", description="Consulta o Manual de Ordem Unida por partes")
async def ordem_unida(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🪖 Manual de Ordem Unida", description="Escolha uma parte no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=OrdemUnidaView())

bot.tree.add_command(ordem)


@bot.tree.command(name="nota", description="Mostra a nota mínima de aprovação de um cargo")
@app_commands.describe(cargo="Cargo para consultar a nota mínima")
@app_commands.choices(cargo=[
    app_commands.Choice(name="Recruta", value="Recruta"),
    app_commands.Choice(name="Soldado", value="Soldado"),
    app_commands.Choice(name="Terceiro-Sargento", value="Terceiro-Sargento"),
    app_commands.Choice(name="Segundo-Sargento", value="Segundo-Sargento"),
    app_commands.Choice(name="Primeiro-Sargento", value="Primeiro-Sargento"),
])
async def nota(interaction: discord.Interaction, cargo: app_commands.Choice[str]):
    valor = NOTAS_APROVACAO.get(cargo.value, "—")
    embed = discord.Embed(
        title=f"🎯 Nota mínima — {cargo.value}",
        description=f"**{cargo.value}** precisa de **{valor}** para aprovação.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="cdp", description="Mostra a capacitação de patente de cada patente")
async def cp(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📅 Capacitação de Patente", description="Capacitação de cada patente:",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    for grupo, itens in CAPACITACAO.items():
        embed.add_field(name=f"| {grupo} |", value="\n".join(formatar_linha_cp(item) for item in itens), inline=False)
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="hierarquia", description="Mostra a hierarquia completa do Exército")
async def hierarquia(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🪖 Hierarquia do Exército", description=montar_texto_hierarquia()[:4000],
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


historico = app_commands.Group(name="historico", description="Consultas do histórico do Exército")

@historico.command(name="presidencial", description="Histórico de Presidentes e Vice-Presidentes eleitos")
async def historico_presidencial(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🗳️ Histórico Presidencial", description="Escolha uma opção no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=HistoricoPresidencialView())

bot.tree.add_command(historico)


@bot.tree.command(name="processos", description="Processos seletivos do Exército Brasileiro")
async def processos(interaction: discord.Interaction):
    embed = embed_info(
        "📑 Processos Seletivos & Designações",
        "> ⤷ **Cursos:** EsPCEx, ESA, ERP, CIOU e CFAP.\n"
        "> ⤷ **Subdivisões:** STM e SGEx.\n"
        "> ⤷ **Divisões:** BPE, BFE e BAC.\n"
        "> ⤷ **Unidade:** CIE.\n"
        "> ⤷ **Especialização:** COpEsp.\n"
        "> ⤷ **Setores:** Investidores e SCI.\n\n"
        "Cada militar pode participar de no máximo **dois cursos** e **quatro funções**.",
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="pronomes", description="Consulta os pronomes vigentes do Exército por categoria")
async def pronomes(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🏷️ Pronomes Vigentes — EB do Apex", description="Escolha uma categoria no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=PronomesView())


@bot.tree.command(name="normas", description="Consulta as Normas e Procedimentos de Arquivamentos Administrativos")
async def normas(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🗂️ Normas e Procedimentos", description="Escolha uma categoria no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=NormasView())


@bot.tree.command(name="administrador", description="O que os administradores/moderadores fazem no EB do Apex")
async def administrador(interaction: discord.Interaction):
    embed = embed_info(
        "🛠️ Administradores / Moderadores",
        "🔗 **[CLIQUE AQUI!](https://docs.google.com/document/d/1Od0rpORegpcvtwATTwaSYbvERpjib5pA4V_xyaDV5EE/edit?usp=sharing)**",
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="vedacao", description="Consulta o manual de Vedação de Acessos e Exilados Permanentes")
async def vedacao(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🚫 Vedação de Acessos e Critérios de Banimento", description="Escolha uma parte no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=VedacaoView())


manual = app_commands.Group(name="manual", description="Manuais do Exército Brasileiro")

@manual.command(name="recruta", description="Consulta o Manual do Recruta por partes")
async def manual_recruta(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📘 Manual do Recruta", description="Escolha uma parte no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=ManualRecrutaView())

@manual.command(name="cabo", description="Consulta o Manual do Cabo por partes")
async def manual_cabo(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📘 Manual do Cabo", description="Escolha uma parte no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=ManualCaboView())

bot.tree.add_command(manual)


@bot.tree.command(name="requisitos", description="Consulta a patente e os requisitos de cada órgão")
async def requisitos(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📌 Requisitos dos Órgãos", description="Escolha um órgão no menu abaixo.",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=RequisitosView())


@bot.tree.command(name="lema", description="Mostra o lema da Ordem Rubra")
async def lema(interaction: discord.Interaction):
    embed = discord.Embed(
        title="☀️ Lema da Ordem Rubra",
        description=f'*"{LEMA_TEXTO}"*\n\n**{LEMA_GRITO}**',
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)

# ==============================
# ENTRADA / SAÍDA
# ==============================
@bot.tree.command(name="entrar", description="Define o canal de boas-vindas automático")
@is_staff()
@app_commands.describe(canal="Canal que vai receber as mensagens de boas-vindas")
async def entrar(interaction: discord.Interaction, canal: discord.TextChannel):
    dados = carregar_entrada_saida()
    guild_id = str(interaction.guild.id)
    dados.setdefault(guild_id, {})
    dados[guild_id]["canal_entrada"] = canal.id
    salvar_entrada_saida(dados)
    await interaction.response.send_message(f"✅ Canal de entrada definido como {canal.mention}.", ephemeral=True)


@bot.tree.command(name="sair", description="Define o canal de despedida automático")
@is_staff()
@app_commands.describe(canal="Canal que vai receber as mensagens de saída")
async def sair(interaction: discord.Interaction, canal: discord.TextChannel):
    dados = carregar_entrada_saida()
    guild_id = str(interaction.guild.id)
    dados.setdefault(guild_id, {})
    dados[guild_id]["canal_saida"] = canal.id
    salvar_entrada_saida(dados)
    await interaction.response.send_message(f"✅ Canal de saída definido como {canal.mention}.", ephemeral=True)

# ==============================
# DROPDOWNS
# ==============================
dropdown = app_commands.Group(name="dropdown", description="Gerenciar dropdowns customizados")

def parsear_opcoes(opcoes_str: str) -> list:
    novas = []
    values_vistos = set()
    for bloco in opcoes_str.split(";"):
        bloco = bloco.strip()
        if not bloco: continue
        if "|" not in bloco:
            raise ValueError(f"Bloco sem '|': `{bloco}`")
        label, cargos_str = bloco.split("|", 1)
        label = label.strip()
        if not label:
            raise ValueError(f"Label vazio em: `{bloco}`")
        cargos = [c.strip() for c in cargos_str.split(",") if c.strip()]
        if not cargos:
            raise ValueError(f"Nenhum cargo em: `{bloco}`")
        for c in cargos: int(c)
        value = label.lower().replace(" ", "_")[:100]
        if value in values_vistos:
            raise ValueError(f"Opção duplicada: `{label}` — use labels diferentes.")
        values_vistos.add(value)
        novas.append({"label": label, "value": value, "cargos": cargos})
    if not novas:
        raise ValueError("Nenhuma opção válida encontrada.")
    return novas


@dropdown.command(name="create", description="Cria e envia um dropdown")
@is_staff()
@app_commands.describe(
    canal="Canal onde o dropdown será enviado", titulo="Título do embed",
    descricao="Descrição do embed", placeholder="Texto exibido no dropdown",
    cor_hex="Cor em hexadecimal (ex: B40000)",
    opcoes="(Opcional) Formato: Label|cargo1,cargo2;Label2|cargo3",
)
async def dropdown_create(
    interaction: discord.Interaction, canal: discord.TextChannel, titulo: str,
    descricao: str, placeholder: str, cor_hex: str, opcoes: Optional[str] = None,
):
    try:
        cor_int = int(cor_hex.replace("#", "").strip(), 16)
        if not (0 <= cor_int <= 0xFFFFFF): raise ValueError
    except ValueError:
        await interaction.response.send_message("❌ Cor inválida. Use hexadecimal, ex: `B40000`.", ephemeral=True)
        return

    opcoes_parsed = []
    if opcoes:
        try: opcoes_parsed = parsear_opcoes(opcoes)
        except Exception as e:
            await interaction.response.send_message(f"❌ Formato inválido: {e}", ephemeral=True)
            return

    cid = gerar_id_dropdown()
    dados = carregar_dropdowns()
    dados[cid] = {
        "titulo": titulo, "descricao": descricao, "placeholder": placeholder,
        "cor": cor_int, "canal_id": canal.id, "message_id": None, "opcoes": opcoes_parsed,
    }

    config = dados[cid]
    embed = construir_embed_dropdown(config)
    view = construir_view_dropdown(cid, config)

    try:
        msg = await canal.send(embed=embed, view=view)
    except discord.Forbidden:
        await interaction.response.send_message(f"❌ Sem permissão em {canal.mention}.", ephemeral=True)
        return
    except Exception as e:
        await interaction.response.send_message(f"❌ Erro: {e}", ephemeral=True)
        return

    config["message_id"] = msg.id
    salvar_dropdowns(dados)
    if len(view.children) > 0:
        bot.add_view(view)
    await interaction.response.send_message(f"✅ Dropdown `{cid}` criado em {canal.mention}!", ephemeral=True)


@dropdown.command(name="list", description="Lista todos os dropdowns criados")
@is_staff()
async def dropdown_list(interaction: discord.Interaction):
    dados = carregar_dropdowns()
    if not dados:
        await interaction.response.send_message("📭 Nenhum dropdown criado ainda.", ephemeral=True)
        return
    linhas = []
    for cid, cfg in dados.items():
        canal = interaction.guild.get_channel(cfg["canal_id"])
        linhas.append(f"**`{cid}`** — {cfg['titulo']} (#{canal.name if canal else '?'}) — {len(cfg['opcoes'])} opções")
    embed = discord.Embed(title="🎛️ Dropdowns criados", description="\n".join(linhas)[:4000], color=COR_SANGUE)
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, ephemeral=True)


@dropdown.command(name="delete", description="Deleta um dropdown do banco")
@is_staff()
@app_commands.describe(id_dropdown="ID do dropdown")
async def dropdown_delete(interaction: discord.Interaction, id_dropdown: str):
    dados = carregar_dropdowns()
    if id_dropdown not in dados:
        await interaction.response.send_message("❌ ID não encontrado.", ephemeral=True)
        return
    del dados[id_dropdown]
    salvar_dropdowns(dados)
    await interaction.response.send_message(f"🗑️ Dropdown `{id_dropdown}` removido.", ephemeral=True)

bot.tree.add_command(dropdown)

# ==============================
# MODERAÇÃO
# ==============================
@bot.tree.command(name="ban", description="Bane um membro do servidor")
@is_staff()
@app_commands.describe(membro="Membro a ser banido", motivo="Motivo do banimento")
async def ban(interaction: discord.Interaction, membro: discord.Member, motivo: str = "Não especificado"):
    if membro.top_role >= interaction.guild.me.top_role:
        await interaction.response.send_message("❌ Não posso banir este membro.")
        return
    try:
        await membro.ban(reason=f"{interaction.user} | {motivo}")
        embed = discord.Embed(
            title="🔴 Banimento Executado",
            description=f"**Membro:** {membro.mention}\n**Motivo:** {motivo}\n**Moderador:** {interaction.user.mention}",
            color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        await interaction.response.send_message(f"❌ Erro ao banir: {e}")


@bot.tree.command(name="kick", description="Expulsa um membro do servidor")
@is_staff()
@app_commands.describe(membro="Membro a ser expulso", motivo="Motivo da expulsão")
async def kick(interaction: discord.Interaction, membro: discord.Member, motivo: str = "Não especificado"):
    if membro.top_role >= interaction.guild.me.top_role:
        await interaction.response.send_message("❌ Não posso expulsar este membro.")
        return
    try:
        await membro.kick(reason=f"{interaction.user} | {motivo}")
        embed = discord.Embed(
            title="🟠 Expulsão Executada",
            description=f"**Membro:** {membro.mention}\n**Motivo:** {motivo}\n**Moderador:** {interaction.user.mention}",
            color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        await interaction.response.send_message(f"❌ Erro ao expulsar: {e}")


@bot.tree.command(name="mute", description="Silencia um membro temporariamente (timeout)")
@is_staff()
@app_commands.describe(membro="Membro a ser silenciado", duracao="Duração (ex: 10m, 1h, 1d)", motivo="Motivo")
async def mute(interaction: discord.Interaction, membro: discord.Member, duracao: str, motivo: str = "Não especificado"):
    dur_limpa = duracao.lower().replace(" ", "")
    if not re.fullmatch(r"(\d+[smhd])+", dur_limpa):
        await interaction.response.send_message("❌ Formato inválido. Use: `10m`, `1h`, `2d`.", ephemeral=True)
        return
    total = datetime.timedelta()
    for valor, unidade in re.findall(r"(\d+)([smhd])", dur_limpa):
        v = int(valor)
        if unidade == 's': total += datetime.timedelta(seconds=v)
        elif unidade == 'm': total += datetime.timedelta(minutes=v)
        elif unidade == 'h': total += datetime.timedelta(hours=v)
        elif unidade == 'd': total += datetime.timedelta(days=v)
    if total > datetime.timedelta(days=28):
        await interaction.response.send_message("❌ Duração máxima: 28 dias.")
        return
    if total < datetime.timedelta(seconds=60):
        await interaction.response.send_message("❌ Duração mínima: 60 segundos (limite do Discord).")
        return
    try:
        await membro.timeout(total, reason=f"{interaction.user} | {motivo}")
        embed = discord.Embed(
            title="🟡 Membro Silenciado",
            description=f"**Membro:** {membro.mention}\n**Duração:** {duracao}\n**Motivo:** {motivo}\n**Moderador:** {interaction.user.mention}",
            color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        await interaction.response.send_message(f"❌ Erro ao silenciar: {e}")


@bot.tree.command(name="unmute", description="Remove o silenciamento de um membro")
@is_staff()
@app_commands.describe(membro="Membro a ser dessilenciado")
async def unmute(interaction: discord.Interaction, membro: discord.Member):
    try:
        await membro.timeout(None, reason=f"Unmute por {interaction.user}")
        embed = discord.Embed(
            title="🔊 Membro Dessilenciado",
            description=f"**Membro:** {membro.mention}\n**Moderador:** {interaction.user.mention}",
            color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        await interaction.response.send_message(f"❌ Erro: {e}")


@bot.tree.command(name="unban", description="Remove o banimento de um usuário pelo ID")
@is_staff()
@app_commands.describe(user_id="ID do usuário banido", motivo="Motivo do unban")
async def unban(interaction: discord.Interaction, user_id: str, motivo: str = "Não especificado"):
    try:
        user = await bot.fetch_user(int(user_id))
        await interaction.guild.unban(user, reason=f"{interaction.user} | {motivo}")
        embed = discord.Embed(
            title="🟢 Banimento Removido",
            description=f"**Usuário:** {user.mention} (`{user.id}`)\n**Motivo:** {motivo}\n**Moderador:** {interaction.user.mention}",
            color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.response.send_message(embed=embed)
    except discord.NotFound:
        await interaction.response.send_message("❌ Usuário não encontrado ou não está banido.")
    except Exception as e:
        await interaction.response.send_message(f"❌ Erro: {e}")


@bot.tree.command(name="warning", description="Aplica uma advertência a um membro")
@is_staff()
@app_commands.describe(membro="Membro a ser advertido", motivo="Motivo da advertência")
async def warning(interaction: discord.Interaction, membro: discord.Member, motivo: str = "Não especificado"):
    dados = carregar_warnings()
    guild_id = str(interaction.guild.id)
    user_id = str(membro.id)
    dados.setdefault(guild_id, {}).setdefault(user_id, [])
    dados[guild_id][user_id].append({
        "motivo": motivo, "moderador": str(interaction.user),
        "data": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    })
    salvar_warnings(dados)
    total = len(dados[guild_id][user_id])
    embed = discord.Embed(
        title="⚠️ Advertência Registrada",
        description=f"**Membro:** {membro.mention}\n**Motivo:** {motivo}\n**Moderador:** {interaction.user.mention}\n**Total:** {total}",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)
    try:
        await membro.send(f"⚠️ Você recebeu uma advertência no servidor **{interaction.guild.name}**.\n**Motivo:** {motivo}\n**Total:** {total}")
    except discord.Forbidden:
        pass


@bot.tree.command(name="warnings", description="Mostra as advertências de um membro")
@is_staff()
@app_commands.describe(membro="Membro para consultar")
async def warnings(interaction: discord.Interaction, membro: discord.Member):
    dados = carregar_warnings()
    guild_id = str(interaction.guild.id)
    user_id = str(membro.id)
    lista = dados.get(guild_id, {}).get(user_id, [])
    if not lista:
        await interaction.response.send_message(f"✅ {membro.mention} não tem advertências.")
        return
    embed = discord.Embed(title=f"⚠️ Advertências de {membro.display_name}", color=COR_SANGUE)
    for i, w in enumerate(lista, 1):
        embed.add_field(name=f"#{i} — {w['data'][:10]}", value=f"**Motivo:** {w['motivo']}\n**Por:** {w['moderador']}", inline=False)
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="clearwarnings", description="Remove todas as advertências de um membro")
@is_staff()
@app_commands.describe(membro="Membro para limpar advertências")
async def clearwarnings(interaction: discord.Interaction, membro: discord.Member):
    dados = carregar_warnings()
    guild_id = str(interaction.guild.id)
    user_id = str(membro.id)
    if guild_id in dados and user_id in dados[guild_id]:
        dados[guild_id][user_id] = []
        salvar_warnings(dados)
        await interaction.response.send_message(f"🧹 Advertências de {membro.mention} limpas.")
    else:
        await interaction.response.send_message(f"✅ {membro.mention} já não tinha advertências.")

# ==============================
# LIMPEZA
# ==============================
@bot.tree.command(name="clear", description="Apaga uma quantidade específica de mensagens do canal")
@is_staff()
@app_commands.describe(quantidade="Quantidade de mensagens a apagar (1-100)")
async def clear(interaction: discord.Interaction, quantidade: int):
    if quantidade < 1 or quantidade > 100:
        await interaction.response.send_message("❌ Use um valor entre **1** e **100**.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    try:
        deletadas = await interaction.channel.purge(limit=quantidade)
        embed = discord.Embed(
            title="🧹 Limpeza Executada",
            description=f"**Canal:** {interaction.channel.mention}\n**Mensagens apagadas:** {len(deletadas)}\n**Moderador:** {interaction.user.mention}",
            color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.followup.send(embed=embed, ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Erro ao limpar: {e}", ephemeral=True)


@bot.tree.command(name="clearuser", description="Apaga mensagens de um usuário específico no canal")
@is_staff()
@app_commands.describe(membro="Membro cujas mensagens serão apagadas", quantidade="Quantidade (1-100)")
async def clearuser(interaction: discord.Interaction, membro: discord.Member, quantidade: int = 100):
    if quantidade < 1 or quantidade > 100:
        await interaction.response.send_message("❌ Use um valor entre **1** e **100**.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    try:
        deletadas = await interaction.channel.purge(limit=quantidade, check=lambda m: m.author.id == membro.id)
        embed = discord.Embed(
            title="🧹 Limpeza por Usuário",
            description=f"**Canal:** {interaction.channel.mention}\n**Usuário:** {membro.mention}\n**Mensagens apagadas:** {len(deletadas)}\n**Moderador:** {interaction.user.mention}",
            color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.followup.send(embed=embed, ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Erro: {e}", ephemeral=True)


@bot.tree.command(name="clearbot", description="Apaga mensagens de bots no canal")
@is_staff()
@app_commands.describe(quantidade="Quantidade (1-100)")
async def clearbot(interaction: discord.Interaction, quantidade: int = 100):
    if quantidade < 1 or quantidade > 100:
        await interaction.response.send_message("❌ Use um valor entre **1** e **100**.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    try:
        deletadas = await interaction.channel.purge(limit=quantidade, check=lambda m: m.author.bot)
        embed = discord.Embed(
            title="🧹 Limpeza de Bots",
            description=f"**Canal:** {interaction.channel.mention}\n**Mensagens apagadas:** {len(deletadas)}\n**Moderador:** {interaction.user.mention}",
            color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.followup.send(embed=embed, ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Erro: {e}", ephemeral=True)

# ==============================
# DUPE
# ==============================
class DupeConfirmView(discord.ui.View):
    def __init__(self, autor_id: int, canal_original: discord.TextChannel):
        super().__init__(timeout=60)
        self.autor_id = autor_id
        self.canal_original = canal_original

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("❌ Apenas quem executou o comando pode confirmar.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="💥 Confirmar Dupe", style=discord.ButtonStyle.danger)
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button):
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content="💥 **Dupe autorizado.** Clonando canal...", view=self)
        canal_antigo = self.canal_original
        try:
            canal_novo = await canal_antigo.clone(reason=f"Dupe por {interaction.user}")
            await canal_novo.edit(position=canal_antigo.position)
            await canal_antigo.delete(reason=f"Dupe por {interaction.user}")
            embed = discord.Embed(
                title="💥 Canal Duplicado",
                description=f"Canal recriado.\n**Executor:** {interaction.user.mention}",
                color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
            )
            embed.set_footer(text=FOOTER)
            await canal_novo.send(embed=embed)
        except Exception as e:
            await interaction.followup.send(f"❌ Erro: {e}", ephemeral=True)

    @discord.ui.button(label="❌ Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content="❌ **Dupe cancelado.**", view=self)


@bot.tree.command(name="dupe", description="Clona o canal e apaga o antigo")
@is_staff()
async def dupe(interaction: discord.Interaction):
    if not isinstance(interaction.channel, discord.TextChannel):
        await interaction.response.send_message("❌ Apenas canais de texto.", ephemeral=True)
        return
    embed = discord.Embed(
        title="💥 Confirmação de Dupe",
        description=f"Vai clonar {interaction.channel.mention} e apagar o original. Tem certeza?",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    view = DupeConfirmView(interaction.user.id, interaction.channel)
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

# ==============================
# SLOWMODE / LOCK
# ==============================
@bot.tree.command(name="slowmode", description="Define o modo lento do canal em segundos")
@is_staff()
@app_commands.describe(segundos="Segundos entre mensagens (0 desativa)")
async def slowmode(interaction: discord.Interaction, segundos: int):
    if segundos < 0 or segundos > 21600:
        await interaction.response.send_message("❌ Use entre 0 e 21600 segundos.", ephemeral=True)
        return
    await interaction.channel.edit(slowmode_delay=segundos)
    if segundos == 0:
        await interaction.response.send_message("⚡ Modo lento **desativado**.")
    else:
        await interaction.response.send_message(f"🐢 Modo lento definido para **{segundos}s**.")


@bot.tree.command(name="lock", description="Tranca o canal para @everyone")
@is_staff()
async def lock(interaction: discord.Interaction):
    overwrite = interaction.channel.overwrites_for(interaction.guild.default_role)
    overwrite.send_messages = False
    await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
    await interaction.response.send_message("🔒 Canal trancado.")


@bot.tree.command(name="unlock", description="Destranca o canal para @everyone")
@is_staff()
async def unlock(interaction: discord.Interaction):
    overwrite = interaction.channel.overwrites_for(interaction.guild.default_role)
    overwrite.send_messages = None
    await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
    await interaction.response.send_message("🔓 Canal destrancado.")

# ==============================
# UTILITÁRIOS
# ==============================
@bot.tree.command(name="userinfo", description="Mostra informações de um usuário")
@app_commands.describe(membro="Membro para consultar (opcional)")
async def userinfo(interaction: discord.Interaction, membro: discord.Member = None):
    membro = membro or interaction.user
    embed = discord.Embed(title=f"👤 {membro}", color=COR_SANGUE)
    embed.set_thumbnail(url=membro.display_avatar.url)
    embed.add_field(name="ID", value=membro.id, inline=True)
    embed.add_field(name="Apelido", value=membro.nick or "Nenhum", inline=True)
    embed.add_field(name="Bot?", value="Sim" if membro.bot else "Não", inline=True)
    embed.add_field(name="Conta criada", value=membro.created_at.strftime("%d/%m/%Y"), inline=True)
    embed.add_field(name="Entrou em", value=membro.joined_at.strftime("%d/%m/%Y") if membro.joined_at else "?", inline=True)
    embed.add_field(name="Cargo mais alto", value=membro.top_role.mention, inline=True)
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="serverinfo", description="Mostra informações do servidor")
async def serverinfo(interaction: discord.Interaction):
    g = interaction.guild
    embed = discord.Embed(title=f"🏰 {g.name}", color=COR_SANGUE)
    if g.icon: embed.set_thumbnail(url=g.icon.url)
    embed.add_field(name="ID", value=g.id, inline=True)
    embed.add_field(name="Dono", value=g.owner.mention, inline=True)
    embed.add_field(name="Membros", value=g.member_count, inline=True)
    embed.add_field(name="Canais", value=len(g.channels), inline=True)
    embed.add_field(name="Cargos", value=len(g.roles), inline=True)
    embed.add_field(name="Criado em", value=g.created_at.strftime("%d/%m/%Y"), inline=True)
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="avatar", description="Mostra o avatar de um usuário")
@app_commands.describe(membro="Membro (opcional)")
async def avatar(interaction: discord.Interaction, membro: discord.Member = None):
    membro = membro or interaction.user
    embed = discord.Embed(title=f"🖼️ Avatar de {membro.display_name}", color=COR_SANGUE)
    embed.set_image(url=membro.display_avatar.url)
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)

# ==============================
# 💰 ECONOMIA — GLITCHCOINS
# ==============================
@bot.tree.command(name="saldo", description="Mostra seu saldo de Glitchcoins ou de outro membro")
@app_commands.describe(membro="Membro para consultar (opcional)")
async def saldo(interaction: discord.Interaction, membro: discord.Member = None):
    alvo = membro or interaction.user
    coins = get_saldo(alvo.id)
    embed = discord.Embed(
        title="💰 Saldo — Glitchcoins", description=f"{alvo.mention} possui **{coins:,} Glitchcoins** 🪙",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="add_glitch", description="[ADMIN] Adiciona Glitchcoins a um membro")
@app_commands.describe(membro="Membro que receberá os coins", quantidade="Quantidade a adicionar")
async def add_glitch(interaction: discord.Interaction, membro: discord.Member, quantidade: int):
    if interaction.user.id != ADMIN_ECONOMIA_ID:
        await interaction.response.send_message("❌ Apenas o administrador da economia pode usar este comando.", ephemeral=True)
        return
    if quantidade <= 0:
        await interaction.response.send_message("❌ A quantidade deve ser maior que 0.", ephemeral=True)
        return
    add_saldo(membro.id, quantidade)
    novo_saldo = get_saldo(membro.id)
    embed = discord.Embed(
        title="✅ Glitchcoins Adicionados",
        description=f"**{quantidade:,} Glitchcoins** adicionados para {membro.mention}.\nNovo saldo: **{novo_saldo:,} Glitchcoins** 🪙",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="remover_glitch", description="[ADMIN] Remove Glitchcoins de um membro")
@app_commands.describe(membro="Membro que perderá os coins", quantidade="Quantidade a remover")
async def remover_glitch(interaction: discord.Interaction, membro: discord.Member, quantidade: int):
    if interaction.user.id != ADMIN_ECONOMIA_ID:
        await interaction.response.send_message("❌ Apenas o administrador da economia pode usar este comando.", ephemeral=True)
        return
    if quantidade <= 0:
        await interaction.response.send_message("❌ A quantidade deve ser maior que 0.", ephemeral=True)
        return
    saldo_atual = get_saldo(membro.id)
    if saldo_atual <= 0:
        await interaction.response.send_message(f"❌ {membro.mention} não tem Glitchcoins para remover.", ephemeral=True)
        return
    removido = min(quantidade, saldo_atual)
    set_saldo(membro.id, saldo_atual - removido)
    novo_saldo = get_saldo(membro.id)
    embed = discord.Embed(
        title="🗑️ Glitchcoins Removidos",
        description=f"**{removido:,} Glitchcoins** removidos de {membro.mention}.\nNovo saldo: **{novo_saldo:,} Glitchcoins** 🪙",
        color=COR_SANGUE, timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="trabalhar", description="Colete seus Glitchcoins diários (uma vez por dia)")
async def trabalhar(interaction: discord.Interaction):
    daily = carregar_daily()
    uid = str(interaction.user.id)
    agora = datetime.datetime.now(datetime.timezone.utc)

    if uid in daily:
        ultimo = datetime.datetime.fromisoformat(daily[uid])
        diff = agora - ultimo
        if diff.total_seconds() < 86400:
            restante = 86400 - diff.total_seconds()
            horas = int(restante // 3600)
            minutos = int((restante % 3600) // 60)
            await interaction.response.send_message(
                f"⏰ Você já trabalhou hoje! Volte em **{horas}h {minutos}m**.", ephemeral=True
            )
            return

    ganho = random.randint(100, 1000)
    add_saldo(interaction.user.id, ganho)
    daily[uid] = agora.isoformat()
    salvar_daily(daily)

    frases = [
        "Você fez horas extras no quartel",
        "Você vendeu informações secretas",
        "Você completou uma missão de reconhecimento",
        "Você treinou recrutas e foi recompensado",
        "Você participou de uma operação especial",
    ]
    embed = discord.Embed(
        title="💼 Trabalho Concluído!",
        description=(
            f"{random.choice(frases)} e recebeu **{ganho:,} Glitchcoins** 🪙\n\n"
            f"Saldo atual: **{get_saldo(interaction.user.id):,} Glitchcoins**"
        ),
        color=COR_SANGUE, timestamp=agora,
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="apostar", description="Aposte seus Glitchcoins! (0 = bônus grátis entre 10-100)")
@app_commands.describe(quantidade="Quantidade para apostar (0 para bônus grátis)")
async def apostar(interaction: discord.Interaction, quantidade: int):
    uid = interaction.user.id
    if quantidade < 0:
        await interaction.response.send_message("❌ A aposta não pode ser negativa.", ephemeral=True)
        return

    if quantidade == 0:
        bonus_db = carregar_aposta_bonus()
        uid_str = str(uid)
        agora = datetime.datetime.now(datetime.timezone.utc)
        if uid_str in bonus_db:
            ultimo = datetime.datetime.fromisoformat(bonus_db[uid_str])
            diff = (agora - ultimo).total_seconds()
            if diff < 3600:
                restante = int(3600 - diff)
                await interaction.response.send_message(
                    f"⏰ Bônus em cooldown! Aguarde **{restante // 60}m {restante % 60}s**.",
                    ephemeral=True,
                )
                return
        bonus = random.randint(10, 100)
        add_saldo(uid, bonus)
        bonus_db[uid_str] = agora.isoformat()
        salvar_aposta_bonus(bonus_db)
        embed = discord.Embed(
            title="🎁 Bônus Grátis!",
            description=(
                f"Você recebeu **{bonus} Glitchcoins** de bônus grátis 🪙\n\n"
                f"Saldo atual: **{get_saldo(uid):,} Glitchcoins**\n"
                f"_(Disponível novamente em 1 hora)_"
            ),
            color=discord.Color.gold(), timestamp=agora,
        )
        embed.set_footer(text=FOOTER)
        await interaction.response.send_message(embed=embed)
        return

    saldo_atual = get_saldo(uid)
    if quantidade > saldo_atual:
        await interaction.response.send_message(
            f"❌ Saldo insuficiente! Você tem **{saldo_atual:,} Glitchcoins**.", ephemeral=True
        )
        return

    if random.random() < 0.45:
        multiplicador = random.choice([1.5, 2.0, 2.5, 3.0])
        ganho = int(quantidade * multiplicador)
        set_saldo(uid, saldo_atual - quantidade + ganho)
        embed = discord.Embed(
            title="🎰 Lorrita — Você GANHOU!",
            description=(
                f"🎉 Multiplicador: **{multiplicador}x**\n"
                f"Apostou: **{quantidade:,}** | Ganhou: **{ganho:,} Glitchcoins** 🪙\n\n"
                f"Saldo atual: **{get_saldo(uid):,} Glitchcoins**"
            ),
            color=discord.Color.green(), timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
    else:
        set_saldo(uid, saldo_atual - quantidade)
        embed = discord.Embed(
            title="🎰 Lorrita — Você PERDEU!",
            description=(
                f"💸 Mais sorte na próxima vez.\n"
                f"Perdeu: **{quantidade:,} Glitchcoins** 🪙\n\n"
                f"Saldo atual: **{get_saldo(uid):,} Glitchcoins**"
            ),
            color=discord.Color.red(), timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)

# ==============================
# 💍 CASAMENTO
# ==============================
class CasamentoView(discord.ui.View):
    def __init__(self, solicitante: discord.Member, alvo: discord.Member):
        super().__init__(timeout=60)
        self.solicitante = solicitante
        self.alvo = alvo

    @discord.ui.button(label="💍 Aceitar", style=discord.ButtonStyle.success)
    async def aceitar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.alvo.id:
            await interaction.response.send_message("❌ Este pedido não é para você.", ephemeral=True)
            return
        saldo_sol = get_saldo(self.solicitante.id)
        saldo_alvo = get_saldo(self.alvo.id)
        if saldo_sol < 50000:
            await interaction.response.send_message(f"❌ {self.solicitante.mention} não tem mais 50.000 Glitchcoins.", ephemeral=True)
            return
        if saldo_alvo < 50000:
            await interaction.response.send_message("❌ Você não tem 50.000 Glitchcoins para o casamento.", ephemeral=True)
            return
        for item in self.children: item.disabled = True
        set_saldo(self.solicitante.id, saldo_sol - 50000)
        set_saldo(self.alvo.id, saldo_alvo - 50000)
        casamentos = carregar_casamentos()
        sid = str(self.solicitante.id); aid = str(self.alvo.id)
        casamentos.setdefault(sid, []); casamentos.setdefault(aid, [])
        if aid not in casamentos[sid]: casamentos[sid].append(aid)
        if sid not in casamentos[aid]: casamentos[aid].append(sid)
        salvar_casamentos(casamentos)
        embed = discord.Embed(
            title="💍 Casamento Realizado!",
            description=f"🎊 {self.solicitante.mention} e {self.alvo.mention} agora são casados!\n\nCada um gastou **50.000 Glitchcoins**. 💕",
            color=discord.Color.pink(), timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="❌ Recusar", style=discord.ButtonStyle.danger)
    async def recusar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.alvo.id:
            await interaction.response.send_message("❌ Este pedido não é para você.", ephemeral=True)
            return
        for item in self.children: item.disabled = True
        embed = discord.Embed(
            title="💔 Pedido Recusado",
            description=f"{self.alvo.mention} recusou o pedido de {self.solicitante.mention}.",
            color=discord.Color.red(), timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.set_footer(text=FOOTER)
        await interaction.response.edit_message(embed=embed, view=self)


@bot.tree.command(name="casar", description="Faça um pedido de casamento (custa 50.000 Glitchcoins cada)")
@app_commands.describe(membro="Membro com quem quer se casar")
async def casar(interaction: discord.Interaction, membro: discord.Member):
    if membro.id == interaction.user.id:
        await interaction.response.send_message("❌ Você não pode se casar consigo mesmo.", ephemeral=True)
        return
    if membro.bot:
        await interaction.response.send_message("❌ Você não pode se casar com um bot.", ephemeral=True)
        return
    saldo_sol = get_saldo(interaction.user.id)
    saldo_alvo = get_saldo(membro.id)
    if saldo_sol < 50000:
        await interaction.response.send_message(f"❌ Você precisa de **50.000 Glitchcoins** para se casar. Você tem **{saldo_sol:,}**.", ephemeral=True)
        return
    if saldo_alvo < 50000:
        await interaction.response.send_message(f"❌ {membro.mention} precisa de **50.000 Glitchcoins** para se casar. Ele(a) tem **{saldo_alvo:,}**.", ephemeral=True)
        return
    view = CasamentoView(interaction.user, membro)
    embed = discord.Embed(
        title="💍 Pedido de Casamento!",
        description=(
            f"{interaction.user.mention} está pedindo {membro.mention} em casamento! 💕\n\n"
            f"Ambos precisam ter **50.000 Glitchcoins** (serão descontados ao aceitar).\n\n"
            f"{membro.mention}, você aceita?"
        ),
        color=discord.Color.pink(), timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed, view=view)


@bot.tree.command(name="casamentos", description="Mostra com quem você ou outro membro é casado")
@app_commands.describe(membro="Membro para consultar (opcional)")
async def casamentos_cmd(interaction: discord.Interaction, membro: discord.Member = None):
    alvo = membro or interaction.user
    casamentos = carregar_casamentos()
    lista_ids = casamentos.get(str(alvo.id), [])
    if not lista_ids:
        await interaction.response.send_message(f"💔 {alvo.mention} não é casado(a) com ninguém.", ephemeral=True)
        return
    mencoes = []
    for uid in lista_ids:
        membro_casado = interaction.guild.get_member(int(uid))
        mencoes.append(membro_casado.mention if membro_casado else f"ID: {uid}")
    embed = discord.Embed(
        title="💍 Casamentos",
        description=f"{alvo.mention} é casado(a) com:\n" + "\n".join(f"💕 {m}" for m in mencoes),
        color=discord.Color.pink(), timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.set_footer(text=FOOTER)
    await interaction.response.send_message(embed=embed)

# ==============================
# 📜 SISTEMA DE PROMOÇÃO E REBAIXAMENTO
# ==============================
CARGOS_HIERARQUIA = [
    "Recruta", "Soldado", "Cabo", "Terceiro-Sargento", "Segundo-Sargento", "Primeiro-Sargento", "Subtenente",
    "Aspirante-a-Oficial", "Segundo-Tenente", "Primeiro-Tenente", "Capitão", "Major", "Tenente-Coronel", 
    "Coronel", "General-de-Brigada", "General-de-Divisão", "General-de-Exército"
]

def obter_cargo_atual(membro: discord.Member):
    for cargo in membro.roles:
        for nome_hierarquia in CARGOS_HIERARQUIA:
            if nome_hierarquia.lower() in cargo.name.lower():
                return cargo
    return None

def buscar_cargo_por_nome(guild: discord.Guild, nome: str):
    exato = discord.utils.find(lambda r: r.name.lower() == nome.lower(), guild.roles)
    if exato: return exato
    return discord.utils.find(lambda r: nome.lower() in r.name.lower(), guild.roles)

async def enviar_boletim(interaction: discord.Interaction, canal_id: int, texto: str):
    canal = interaction.guild.get_channel(canal_id)
    if not canal:
        return False
    try:
        await canal.send(texto)
        return True
    except discord.HTTPException as e:
        print(f"[boletim] erro ao enviar: {e}")
        return False


@bot.tree.command(name="promover", description="[STAFF] Promove um militar")
@is_staff()
@app_commands.describe(
    membro="Militar a ser promovido", motivo="Motivo da promoção",
    responsavel="Quem executou a promoção", permissao="Quem autorizou a promoção",
)
async def promover(interaction: discord.Interaction, membro: discord.Member, motivo: str, responsavel: discord.Member, permissao: discord.Member):
    await interaction.response.defer(ephemeral=True)
    cargo_atual = obter_cargo_atual(membro)
    if not cargo_atual:
        return await interaction.followup.send("❌ Cargo não mapeado.", ephemeral=True)

    idx = next((i for i, nome in enumerate(CARGOS_HIERARQUIA) if nome.lower() in cargo_atual.name.lower()), -1)
    if idx == -1 or idx >= len(CARGOS_HIERARQUIA) - 1:
        return await interaction.followup.send("❌ Já está no topo da hierarquia.", ephemeral=True)

    novo_nome = CARGOS_HIERARQUIA[idx + 1]
    cargo_novo = buscar_cargo_por_nome(interaction.guild, novo_nome)
    if not cargo_novo:
        return await interaction.followup.send(f"❌ Cargo `{novo_nome}` não encontrado.", ephemeral=True)

    try:
        await membro.remove_roles(cargo_atual)
        await membro.add_roles(cargo_novo)
        icone = "<:fer_1:1559996825837248523>"
        texto = (
            f"[{icone}] **Relatório de Promoção!**\n\n"
            f"[{icone}] **Responsável:** {responsavel.mention}\n\n"
            f"[{icone}] **Permissão:** {permissao.mention}\n\n"
            f"[{icone}] **Militar:** {membro.mention}\n\n"
            f"[{icone}] **Novo Cargo:** {cargo_novo.mention}\n\n"
            f"[{icone}] **Motivo:** {motivo}\n\n"
            f"[{icone}] **Data:** {datetime.datetime.now().strftime('%d/%m/%Y')}"
        )
        ok = await enviar_boletim(interaction, CANAL_ADVERTENCIA_ID, texto)
        if not ok:
            await interaction.followup.send(f"⚠️ Ação executada, mas o canal de boletim (`{CANAL_ADVERTENCIA_ID}`) não foi encontrado.", ephemeral=True)
            return
        await interaction.followup.send(f"✅ {membro.mention} promovido(a) para {cargo_novo.name}.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Erro ao promover: {e}", ephemeral=True)


@bot.tree.command(name="rebaixar", description="[STAFF] Rebaixa um militar na hierarquia")
@is_staff()
@app_commands.describe(
    membro="Militar a ser rebaixado", motivo="Motivo do rebaixamento",
    responsavel="Quem executou o rebaixamento", permissao="Quem autorizou o rebaixamento",
)
async def rebaixar(interaction: discord.Interaction, membro: discord.Member, motivo: str, responsavel: discord.Member, permissao: discord.Member):
    await interaction.response.defer(ephemeral=True)
    cargo_atual = obter_cargo_atual(membro)
    if not cargo_atual:
        return await interaction.followup.send("❌ Cargo não mapeado.", ephemeral=True)

    idx = next((i for i, nome in enumerate(CARGOS_HIERARQUIA) if nome.lower() in cargo_atual.name.lower()), -1)
    if idx <= 0:
        return await interaction.followup.send("❌ Já está no menor cargo.", ephemeral=True)

    novo_nome = CARGOS_HIERARQUIA[idx - 1]
    cargo_novo = buscar_cargo_por_nome(interaction.guild, novo_nome)
    if not cargo_novo:
        return await interaction.followup.send(f"❌ Cargo `{novo_nome}` não encontrado.", ephemeral=True)

    try:
        await membro.remove_roles(cargo_atual)
        await membro.add_roles(cargo_novo)
        icone = "<:fer_1:1559996825837248523>"
        texto = (
            f"[{icone}] **Relatório de Rebaixamento!**\n\n"
            f"[{icone}] **Responsável:** {responsavel.mention}\n\n"
            f"[{icone}] **Permissão:** {permissao.mention}\n\n"
            f"[{icone}] **Militar:** {membro.mention}\n\n"
            f"[{icone}] **Novo Cargo:** {cargo_novo.mention}\n\n"
            f"[{icone}] **Motivo:** {motivo}\n\n"
            f"[{icone}] **Data:** {datetime.datetime.now().strftime('%d/%m/%Y')}"
        )
        ok = await enviar_boletim(interaction, CANAL_ADVERTENCIA_ID, texto)
        if not ok:
            await interaction.followup.send(f"⚠️ Ação executada, mas o canal de boletim (`{CANAL_ADVERTENCIA_ID}`) não foi encontrado.", ephemeral=True)
            return
        await interaction.followup.send(f"✅ {membro.mention} rebaixado(a) para {cargo_novo.name}.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Erro ao rebaixar: {e}", ephemeral=True)


# ==============================
# 🪖 SISTEMA DE PUNIÇÃO (JJ's)
# ==============================
@bot.tree.command(name="punir", description="[STAFF] Registra uma punição de JJ's")
@is_staff()
@app_commands.describe(
    alvo="Militar, Cargo ou Texto (ex: @65.ta)", motivo="Motivo da punição",
    tempo="Até quando deverá ser cumprida a punição (ex: Hoje às 00:00)",
    jjs="Digite apenas o número (ex: 3) ou o texto completo (ex: **3 JJ's**)",
    canal_pagamento="Cole o ID, marque o #canal ou digite o nome (aceita **texto**)",
    comprovacao="Ex: Não precisa, ou link do print/vídeo",
    data="Data da punição (ex: 06/12/2026). Deixe vazio para hoje.",
    responsavel="Marque com @, cole o ID ou digite o nome de quem executou",
    permissao="Marque com @, cole o ID ou digite o nome de quem autorizou",
)
async def punir(
    interaction: discord.Interaction, 
    alvo: str, 
    motivo: str, 
    tempo: str,
    jjs: str, 
    canal_pagamento: str, # <-- MUDOU PARA TEXTO AQUI
    comprovacao: str,
    data: str,
    responsavel: str, 
    permissao: str,
):
    await interaction.response.defer(ephemeral=True)
    try:
        data_final = data if data and data.strip() else datetime.datetime.now().strftime("%d/%m/%Y")

        jjs_texto = jjs.strip()
        if jjs_texto.isdigit():
            jjs_texto = f"{jjs_texto} JJ's"

        # Função para formatar o ID ou Menção
        def formatar_usuario(texto):
            texto = texto.strip()
            if texto.isdigit():
                return f"<@{texto}>"
            if texto.startswith("<@") and texto.endswith(">"):
                return texto
            return texto

        # Função para formatar o Canal
        def formatar_canal(texto):
            # Remove os asteriscos que o Discord coloca ou você digita
            texto_limpo = texto.replace("*", "").replace("#", "").strip()
            # Se for um ID numérico, formata como menção de canal <#ID>
            if texto_limpo.isdigit():
                return f"<#{texto_limpo}>"
            # Se for o nome, deixa do jeito que tá (com o # se você digitou)
            return texto

        resp_formatado = formatar_usuario(responsavel)
        perm_formatado = formatar_usuario(permissao)
        canal_formatado = formatar_canal(canal_pagamento)

        # Lógica do alvo (aceita membro, cargo ou texto solto)
        mencao_alvo = alvo
        id_limpo = alvo.replace("<@", "").replace("&", "").replace(">", "").replace("!", "").strip()
        
        if id_limpo.isdigit():
            membro_alvo = interaction.guild.get_member(int(id_limpo))
            if membro_alvo:
                mencao_alvo = membro_alvo.mention
            else:
                cargo_alvo = interaction.guild.get_role(int(id_limpo))
                if cargo_alvo:
                    mencao_alvo = cargo_alvo.mention
        # Se não for ID, apenas mantém o texto que você digitou (ex: ** @65.ta **)
        
        icone = "<:fer_1:1559996825837248523>"
        
        texto_relatorio = (
            f"[{icone}] **Relatório de Punição!**\n\n"
            f"[{icone}] **Responsável:** {resp_formatado}\n\n"
            f"[{icone}] **Permissão:** {perm_formatado}\n\n"
            f"[{icone}] **Punido:** {mencao_alvo}\n\n"
            f"[{icone}] **Motivo:** {motivo}\n\n"
            f"[{icone}] **Até quando deverá ser cumprida a punição:** {tempo}\n\n"
            f"[{icone}] **Punição:** {jjs_texto}\n\n"
            f"[{icone}] **Onde deverá pagar:** {canal_formatado}\n\n"
            f"[{icone}] **Data:** {data_final}\n\n"
            f"[{icone}] **Comprovação:** {comprovacao}"
        )
        
        ok = await enviar_boletim(interaction, CANAL_PUNICAO_ID, texto_relatorio)
        if not ok:
            await interaction.followup.send(f"⚠️ Canal de punição (`{CANAL_PUNICAO_ID}`) não encontrado.", ephemeral=True)
            return

        await interaction.followup.send(f"✅ Punição registrada com sucesso.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Erro ao registrar punição: {e}", ephemeral=True)


# ==============================
# ⚠️ SISTEMA DE ADVERTÊNCIA PROGRESSIVA
# ==============================
@bot.tree.command(name="advertir", description="[STAFF] Aplica advertência automática e registra o relatório")
@is_staff()
@app_commands.describe(
    membro="Militar a ser advertido", motivo="Motivo da advertência",
    responsavel="Quem executou a advertência", permissao="Quem autorizou a advertência",
)
async def advertir(interaction: discord.Interaction, membro: discord.Member, motivo: str, responsavel: discord.Member, permissao: discord.Member):
    await interaction.response.defer(ephemeral=True)

    if membro.get_role(CARGO_ADV_3):
        await interaction.followup.send("❌ Este membro já está na advertência máxima.", ephemeral=True)
        return
    elif membro.get_role(CARGO_ADV_2):
        cargo_add = interaction.guild.get_role(CARGO_ADV_3)
    elif membro.get_role(CARGO_ADV_1):
        cargo_add = interaction.guild.get_role(CARGO_ADV_2)
    else:
        cargo_add = interaction.guild.get_role(CARGO_ADV_1)

    if not cargo_add:
        await interaction.followup.send("❌ Erro: ID do cargo de advertência não configurado.", ephemeral=True)
        return

    try:
        await membro.add_roles(cargo_add, reason=f"Advertência por {interaction.user}")
        icone = "<:fer_1:1559996825837248523>"
        data_hoje = datetime.datetime.now().strftime("%d/%m/%Y")
        
        texto_relatorio = (
            f"[{icone}] **Relatório de Advertência!**\n\n"
            f"[{icone}] **Responsável:** {responsavel.mention}\n\n"
            f"[{icone}] **Permissão:** {permissao.mention}\n\n"
            f"[{icone}] **Advertido:** {membro.mention}\n\n"
            f"[{icone}] **Motivo:** {motivo}\n\n"
            f"[{icone}] **Data:** {data_hoje}\n\n"
            f"[{icone}] **Comprovação:** Não precisa."
        )
        
        ok = await enviar_boletim(interaction, CANAL_ADVERTENCIA_ID, texto_relatorio)
        if not ok:
            await interaction.followup.send(f"⚠️ Canal de advertência (`{CANAL_ADVERTENCIA_ID}`) não encontrado.", ephemeral=True)
            return
        await interaction.followup.send(f"✅ Advertência aplicada com sucesso em {membro.mention}.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Erro ao aplicar advertência: {e}", ephemeral=True)

# ==============================
# ERROS
# ==============================
@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.CommandOnCooldown):
        msg = f"⏰ Aguarde {error.retry_after:.0f}s."
    elif isinstance(error, app_commands.CheckFailure):
        msg = "❌ Você não tem permissão para usar este comando."
    else:
        print(f"[erro] {error}")
        msg = "❌ Erro interno. Tente novamente."
    try:
        if interaction.response.is_done():
            await interaction.followup.send(msg, ephemeral=True)
        else:
            await interaction.response.send_message(msg, ephemeral=True)
    except Exception:
        pass

# ==============================
# INICIALIZAÇÃO
# ==============================
if STAFF_ROLE_ID == 0:
    print("⚠️ STAFF_ROLE_ID não configurado no .env!")

if not DISCORD_TOKEN:
    raise SystemExit("❌ DISCORD_TOKEN ausente no .env ou nas variáveis do Railway!")

bot.run(DISCORD_TOKEN)
