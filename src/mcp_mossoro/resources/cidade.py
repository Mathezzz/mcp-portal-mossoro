"""MCP Resources com contexto urbano, turístico, demográfico e econômico de Mossoró/RN."""

import json

from fastmcp import FastMCP


def register_cidade_resources(mcp: FastMCP) -> None:
    """Registra resources informativos sobre a cidade de Mossoró/RN."""

    @mcp.resource("mossoro://cidade/pracas")
    def pracas_mossoro() -> str:
        """Lista de praças de Mossoró e como são conhecidas popularmente (útil para interpretar objetos de obras e indicações)."""
        return json.dumps(
            {
                "municipio": "Mossoró/RN",
                "pracas": [
                    {
                        "nome_oficial": "Praça Vigário Antônio Joaquim",
                        "conhecida_como": ["Praça da Matriz", "Praça de Santa Luzia"],
                        "bairro": "Centro",
                        "referencia": "Em frente à Catedral de Santa Luzia.",
                    },
                    {
                        "nome_oficial": "Praça Rodolfo Fernandes",
                        "conhecida_como": ["Praça do Pax"],
                        "bairro": "Centro",
                        "referencia": "Área central histórica e de serviços.",
                    },
                    {
                        "nome_oficial": "Praça da Convivência",
                        "conhecida_como": ["Corredor Cultural", "Praça do Corredor Cultural"],
                        "bairro": "Centro",
                        "referencia": "Polo gastronômico, bares e eventos na Av. Rio Branco.",
                    },
                    {
                        "nome_oficial": "Praça Bento Praxedes",
                        "conhecida_como": ["Praça do Codó"],
                        "bairro": "Centro",
                        "referencia": "Próxima ao comércio central.",
                    },
                    {
                        "nome_oficial": "Praça Dom João Costa",
                        "conhecida_como": ["Praça dos Esportes", "Praça da Igreja São Vicente"],
                        "bairro": "Centro / Doze Anos",
                        "referencia": "Área de lazer e práticas esportivas.",
                    },
                    {
                        "nome_oficial": "Praça Rafael Fernandes",
                        "conhecida_como": ["Praça do Palácio da Resistência"],
                        "bairro": "Centro",
                        "referencia": "Sede do Executivo Municipal (Palácio da Resistência).",
                    },
                ],
            },
            ensure_ascii=False,
            indent=2,
        )

    @mcp.resource("mossoro://cidade/pontos-turisticos")
    def pontos_turisticos_mossoro() -> str:
        """Principais pontos turísticos e eventos culturais de Mossoró/RN."""
        return json.dumps(
            {
                "municipio": "Mossoró/RN",
                "pontos_turisticos": [
                    {"nome": "Memorial da Resistência", "tipo": "Histórico/Cultural", "destaque": "História da resistência ao bando de Lampião em 1927."},
                    {"nome": "Teatro Municipal Dix-Huit Rosado", "tipo": "Cultural", "destaque": "Principal casa de espetáculos do Oeste Potiguar."},
                    {"nome": "Estação das Artes Elizeu Ventania", "tipo": "Eventos/Cultura", "destaque": "Palco principal do Mossoró Cidade Junina."},
                    {"nome": "Catedral de Santa Luzia", "tipo": "Religioso/Histórico", "destaque": "Sede da Festa de Santa Luzia (padroeira)."},
                    {"nome": "Museu Histórico Lauro da Escócia", "tipo": "Museu", "destaque": "Acervo histórico regional e paleontológico."},
                    {"nome": "Parque Municipal Maurício de Oliveira", "tipo": "Ecológico/Lazer", "destaque": "Área verde urbana para caminhadas e lazer."},
                    {"nome": "Ponte de Ferro (Ponte Presidente Dutra)", "tipo": "Histórico", "destaque": "Marco ferroviário histórico sobre o Rio Apodi-Mossoró."},
                    {"nome": "Águas Termais (Hotel Thermas)", "tipo": "Lazer/Turismo", "destaque": "Piscinas de águas termais naturais."},
                ],
                "eventos_tradicionais": [
                    "Mossoró Cidade Junina (junho)",
                    "Auto da Liberdade (setembro — celebração da abolição antecipada em 1883)",
                    "Festa de Santa Luzia (dezembro)",
                ],
            },
            ensure_ascii=False,
            indent=2,
        )

    @mcp.resource("mossoro://cidade/populacao")
    def populacao_mossoro() -> str:
        """Dados demográficos gerais de Mossoró/RN para contextualização de indicadores per capita."""
        return json.dumps(
            {
                "municipio": "Mossoró",
                "uf": "RN",
                "regiao": "Oeste Potiguar",
                "gentilico": "mossoroense",
                "populacao_censo_2022_ibge": 264577,
                "posicao_estado": "2º município mais populoso do Rio Grande do Norte (atrás apenas de Natal)",
                "area_territorial_km2_aprox": 2099.3,
                "nota_uso": "Use o número populacional como referência aproximada ao contextualizar receitas ou despesas per capita para o cidadão.",
            },
            ensure_ascii=False,
            indent=2,
        )

    @mcp.resource("mossoro://cidade/empreendimentos")
    def empreendimentos_mossoro() -> str:
        """Tipos de empreendimentos mais populares e perfil de negócios em Mossoró/RN."""
        return json.dumps(
            {
                "municipio": "Mossoró/RN",
                "perfil": "Polo regional de comércio, serviços, saúde e educação do Oeste Potiguar.",
                "segmentos_populares": [
                    "Comércio varejista e atacadista (centro comercial e shoppings)",
                    "Gastronomia, bares e alimentação fora do lar (destaque para o Corredor Cultural e Nova Betânia)",
                    "Serviços de saúde privados, clínicas e laboratórios (atende dezenas de municípios vizinhos)",
                    "Educação superior e cursos técnicos (UERN, UFERSA, IFRN e faculdades privadas)",
                    "Construção civil, loteamentos e mercado imobiliário",
                    "Prestação de serviços especializados para cadeia de petróleo, gás e logística",
                    "Microempreendedores individuais (MEIs) em beleza, oficinas, confecções e entregas",
                ],
            },
            ensure_ascii=False,
            indent=2,
        )

    @mcp.resource("mossoro://cidade/industrias")
    def industrias_mossoro() -> str:
        """Principais indústrias e cadeias produtivas de Mossoró/RN."""
        return json.dumps(
            {
                "municipio": "Mossoró/RN",
                "principais_industrias": [
                    {
                        "setor": "Sal Marinho (Indústria Salineira)",
                        "relevancia": "Mossoró e a região da Costa Branca concentram a maior produção de sal marinho do Brasil.",
                    },
                    {
                        "setor": "Petróleo e Gás Natural (Onshore)",
                        "relevancia": "Maior produtora de petróleo em terra (onshore) do país na Bacia Potiguar, com cadeia de fornecedores e serviços industriais.",
                    },
                    {
                        "setor": "Fruticultura Irrigada (Agronegócio Exportador)",
                        "relevancia": "Polo nacional de exportação de melão e melancia (entorno do polo Mossoró-Assú).",
                    },
                    {
                        "setor": "Cimento, Calcário e Cerâmica",
                        "relevancia": "Extração mineral e produção de insumos para construção civil.",
                    },
                    {
                        "setor": "Energias Renováveis (Eólica e Solar)",
                        "relevancia": "Forte presença de parques eólicos e usinas solares na região Oeste/Costa Branca.",
                    },
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
