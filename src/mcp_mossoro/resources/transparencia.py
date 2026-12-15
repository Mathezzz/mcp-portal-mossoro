"""MCP Resources sobre escopo da API, LGPD e Câmara Municipal de Mossoró."""

import json

from fastmcp import FastMCP

from mcp_mossoro.services.sapl import TIPO_MATERIA_LABEL

VEREADORES_CAMARA_MOSSORO = [
    {"nome": "Alex do Frango", "identificador_sapl": "vereador.alex.frango", "termo_busca": "alex.frango"},
    {"nome": "Cabo Deyvison", "identificador_sapl": "vereador.cabo.deyvison", "termo_busca": "cabo.deyvison"},
    {"nome": "Dr. Cubano", "identificador_sapl": "vereador.dr.cubano", "termo_busca": "dr.cubano"},
    {"nome": "Genilson Alves", "identificador_sapl": "vereador.genilson.alves", "termo_busca": "genilson.alves"},
    {"nome": "Jailson Nogueira", "identificador_sapl": "vereador.jailson.nogueira", "termo_busca": "jailson.nogueira"},
    {"nome": "João Marcelo", "identificador_sapl": "vereador.joao.marcelo", "termo_busca": "joao.marcelo"},
    {"nome": "John Kenneth", "identificador_sapl": "vereador.johnkenneth", "termo_busca": "johnkenneth"},
    {"nome": "Kayo Freire", "identificador_sapl": "vereador.kayo.freire", "termo_busca": "kayo.freire"},
    {"nome": "Lucas das Malhas / Lucas Magalhães", "identificador_sapl": "vereador.lucas.magalhaes", "termo_busca": "lucas.magalhaes"},
    {"nome": "Marcos Antônio", "identificador_sapl": "vereador.marcos.antonio", "termo_busca": "marcos.antonio"},
    {"nome": "Marleide Cunha", "identificador_sapl": "vereador.marleide.cunha", "termo_busca": "marleide.cunha"},
    {"nome": "Mazinho do Saci", "identificador_sapl": "vereador.mazinho.saci", "termo_busca": "mazinho.saci"},
    {"nome": "Ozaniel Mesquita", "identificador_sapl": "vereador.ozanielmesquita", "termo_busca": "ozanielmesquita"},
    {"nome": "Petras", "identificador_sapl": "vereador.petras", "termo_busca": "petras"},
    {"nome": "Plúvia", "identificador_sapl": "vereador.pluvia", "termo_busca": "pluvia"},
    {"nome": "Ricardo de Dodoca", "identificador_sapl": "vereador.ricardo.dodoca", "termo_busca": "ricardo.dodoca"},
    {"nome": "Thiago Marques", "identificador_sapl": "vereador.thiago.marques", "termo_busca": "thiago.marques"},
    {"nome": "Tony Cabelos", "identificador_sapl": "vereador.tony.cabelos", "termo_busca": "tony.cabelos"},
    {"nome": "Vavá", "identificador_sapl": "vereador.vava", "termo_busca": "vava"},
    {"nome": "Vladimir", "identificador_sapl": "vereador.vladimir", "termo_busca": "vladimir"},
    {"nome": "Wiginis Cavalcante", "identificador_sapl": "vereador.wiginis.cavalcante", "termo_busca": "wiginis.cavalcante"},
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
