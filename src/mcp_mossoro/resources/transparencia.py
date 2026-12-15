"""MCP Resources sobre escopo da API, LGPD e Câmara Municipal de Mossoró."""

import html
import json
import re

from fastmcp import FastMCP

from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.services.sapl import TIPO_MATERIA_LABEL

_SAPL_BIOGRAFIA_URL = (
    "https://sistema.mossoro.rn.leg.br/consultas/parlamentar/biografia/biografia_index_html"
)
_TAG_RE = re.compile(r"<[^>]+>")

VEREADORES_CAMARA_MOSSORO = [
    {"nome": "Alex do Frango", "nome_civil": "Alexsandro Vasconcelos Valentim", "cod_parlamentar": 155, "identificador_sapl": "vereador.alex.frango", "termo_busca": "alex.frango"},
    {"nome": "Cabo Deyvison", "nome_civil": "Deyvison Thalles Martins do Nascimento", "cod_parlamentar": 213, "identificador_sapl": "vereador.cabo.deyvison", "termo_busca": "cabo.deyvison"},
    {"nome": "Dr. Cubano", "nome_civil": "Yoanis Infante Rodriguez", "cod_parlamentar": 222, "identificador_sapl": "vereador.dr.cubano", "termo_busca": "dr.cubano"},
    {"nome": "Genilson Alves", "nome_civil": "Genilson Alves de Souza", "cod_parlamentar": 158, "identificador_sapl": "vereador.genilson.alves", "termo_busca": "genilson.alves"},
    {"nome": "Jaílson Nogueira", "nome_civil": "Jaílson Régis Nogueira", "cod_parlamentar": 216, "identificador_sapl": "vereador.jailson.nogueira", "termo_busca": "jailson.nogueira"},
    {"nome": "João Marcelo", "nome_civil": "João Marcelo Fonseca Paiva", "cod_parlamentar": 217, "identificador_sapl": "vereador.joao.marcelo", "termo_busca": "joao.marcelo"},
    {"nome": "John Kenneth", "nome_civil": "John Kenneth Neves da Silva", "cod_parlamentar": 218, "identificador_sapl": "vereador.johnkenneth", "termo_busca": "johnkenneth"},
    {"nome": "Kayo Freire", "nome_civil": "Kayo César Freire da Silva", "cod_parlamentar": 219, "identificador_sapl": "vereador.kayo.freire", "termo_busca": "kayo.freire"},
    {"nome": "Lucas das Malhas", "nome_civil": "Lucas Venâncio Magalhães", "cod_parlamentar": 177, "identificador_sapl": "vereador.lucas.magalhaes", "termo_busca": "lucas.magalhaes"},
    {"nome": "Marleide Cunha", "nome_civil": "Maria Marleide da Cunha Matias", "cod_parlamentar": 178, "identificador_sapl": "vereador.marleide.cunha", "termo_busca": "marleide.cunha"},
    {"nome": "Mazinho do Saci", "nome_civil": "Francisco Ledivaldo Rodrigues", "cod_parlamentar": 214, "identificador_sapl": "vereador.mazinho.saci", "termo_busca": "mazinho.saci"},
    {"nome": "Ozaniel Mesquita", "nome_civil": "Ozaniel Alves de Mesquita", "cod_parlamentar": 142, "identificador_sapl": "vereador.ozanielmesquita", "termo_busca": "ozanielmesquita"},
    {"nome": "Petras", "nome_civil": "Petras Vinícius de Sousa", "cod_parlamentar": 141, "identificador_sapl": "vereador.petras", "termo_busca": "petras"},
    {"nome": "Plúvia", "nome_civil": "Glisiany Plúvia de Oliveira", "cod_parlamentar": 215, "identificador_sapl": "vereador.pluvia", "termo_busca": "pluvia"},
    {"nome": "Raério Emídio", "nome_civil": "Raério Emídio de Araujo", "cod_parlamentar": 144, "identificador_sapl": "vereador.raerio", "termo_busca": "raerio"},
    {"nome": "Ricardo de Dodoca", "nome_civil": "Ricardo Soares Nogueira do Couto", "cod_parlamentar": 150, "identificador_sapl": "vereador.ricardo.dodoca", "termo_busca": "ricardo.dodoca"},
    {"nome": "Thiago Marques", "nome_civil": "Thiago Henrique Gomes Duarte Marques", "cod_parlamentar": 220, "identificador_sapl": "vereador.thiago.marques", "termo_busca": "thiago.marques"},
    {"nome": "Tony Cabelos", "nome_civil": "Antônio José Costa e Silva", "cod_parlamentar": 143, "identificador_sapl": "vereador.tony.cabelos", "termo_busca": "tony.cabelos"},
    {"nome": "Vavá", "nome_civil": "Carlos Wagner de Melo Martinho", "cod_parlamentar": 212, "identificador_sapl": "vereador.vava", "termo_busca": "vava"},
    {"nome": "Vladimir", "nome_civil": "Vladimir de Paula Tavares", "cod_parlamentar": 221, "identificador_sapl": "vereador.vladimir", "termo_busca": "vladimir"},
    {"nome": "Wiginis Cavalcante", "nome_civil": "Francisco Wiginis Soares Cavalcante", "cod_parlamentar": 172, "identificador_sapl": "vereador.wiginis.cavalcante", "termo_busca": "wiginis.cavalcante"},
    {"nome": "Ericsson Leonardo", "nome_civil": "Ericsson Leonardo dos Santos Martins", "cod_parlamentar": 224, "identificador_sapl": "vereador.ericsson", "termo_busca": "ericsson"},
]


def register_transparencia_resources(mcp: FastMCP) -> None:
    """Registra os resources de transparência e câmara municipal."""

    @mcp.resource("mossoro://transparencia/escopo-e-limitacoes")
    def escopo_e_limitacoes() -> str:
        """Regras de escopo, limitações da API e política obrigatória de LGPD."""
        return json.dumps(
            {
                "municipio": "Mossoró/RN",
                "fontes_ativas": [
                    "API REST e-Publica (receita, despesa, despesaOrcamentaria, licitacao, contrato)",
                    "SAPL da Câmara Municipal de Mossoró (matérias legislativas, 1 mês por chamada)",
                    "Portal da Prefeitura de Mossoró - Obras Públicas (listagem mais recente)",
                ],
                "limitacoes": [
                    "Endpoint /pessoal (folha de pagamento e salários) REMOVIDO por LGPD — proibido consultar ou prometer dados de remuneração de servidores.",
                    "Não há dados de gastos individuais de políticos ou vereadores.",
                    "Apenas dados de Mossoró/RN (sem outros municípios).",
                    "Dados não são em tempo real e podem apresentar atraso de divulgação.",
                    "Dados pessoais sensíveis são mascarados por LGPD.",
                ],
            },
            ensure_ascii=False,
            indent=2,
        )

    @mcp.resource("mossoro://camara/vereadores")
    def lista_vereadores() -> str:
        """Lista de vereadores da Câmara de Mossoró e instruções de como escrever o filtro nas ferramentas."""
        return json.dumps(
            {
                "instrucoes_consulta": (
                    "Para filtrar um vereador na ferramenta 'get_indicacoes_vereadores', passe o valor do campo "
                    "'termo_busca' (ou 'identificador_sapl') no parâmetro 'vereador'. O SAPL usa formato com pontos "
                    "e sem acentos (ex.: 'alex.frango' ou 'vereador.alex.frango'). A busca é case-insensitive por "
                    "substring. Evite hífens ou acentos no parâmetro 'vereador'. Caso queira descobrir todos os "
                    "autores protocolados em um mês específico, chame 'get_indicacoes_vereadores' com vereador=None "
                    "e consulte a chave 'por_vereador' da resposta."
                ),
                "instrucoes_resource_individual": (
                    "Para detalhes biográficos e informações individuais de um parlamentar (roadmap futuro: "
                    "mossoro://camara/vereadores/{cod_parlamentar}), utilize o campo 'cod_parlamentar' listado abaixo."
                ),
                "total_listados": len(VEREADORES_CAMARA_MOSSORO),
                "vereadores": VEREADORES_CAMARA_MOSSORO,
            },
            ensure_ascii=False,
            indent=2,
        )

    @mcp.resource("mossoro://camara/tipos-materia")
    def tipos_materia_sapl() -> str:
        """Tabela de códigos de tipos de matéria legislativa no SAPL e seus rótulos legíveis."""
        return json.dumps(
            {
                "instrucoes": "Use o código (ex.: 'IND', 'REQ', 'PDL') no parâmetro 'tipo_materia' de 'get_indicacoes_vereadores', ou 'TODOS'.",
                "tipos": TIPO_MATERIA_LABEL,
            },
            ensure_ascii=False,
            indent=2,
        )

    @mcp.resource("mossoro://camara/vereadores/{cod_parlamentar}")
    async def detalhes_vereador(cod_parlamentar: str) -> str:
        """Retorna dados e biografia oficial do vereador no SAPL pelo cod_parlamentar."""
        try:
            cod_int = int(cod_parlamentar)
        except ValueError:
            return json.dumps(
                {
                    "erro": f"Código de parlamentar inválido: '{cod_parlamentar}'. Informe um número inteiro (ex.: '155').",
                },
                ensure_ascii=False,
                indent=2,
            )

        parlamentar = next(
            (v for v in VEREADORES_CAMARA_MOSSORO if v["cod_parlamentar"] == cod_int),
            None,
        )
        if not parlamentar:
            return json.dumps(
                {
                    "erro": f"Parlamentar com cod_parlamentar={cod_int} não encontrado na lista atual.",
                    "codigos_validos": [v["cod_parlamentar"] for v in VEREADORES_CAMARA_MOSSORO],
                },
                ensure_ascii=False,
                indent=2,
            )

        url_bio = f"{_SAPL_BIOGRAFIA_URL}?cod_parlamentar={cod_int}"
        client = get_http_client()
        html_text, final_url, cache_hit = await client.fetch_html(
            "GET",
            url_bio,
            referer="https://sistema.mossoro.rn.leg.br/consultas/parlamentar/parlamentar_index_html",
        )
        biografia = re.sub(r"\s+", " ", html.unescape(_TAG_RE.sub(" ", html_text))).strip()

        return json.dumps(
            {
                **parlamentar,
                "url_biografia": final_url,
                "cache_hit": cache_hit,
                "biografia": biografia,
            },
            ensure_ascii=False,
            indent=2,
        )
