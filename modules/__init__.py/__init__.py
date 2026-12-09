"""Módulos do PedroNet Recon.

- config: carregamento e validação da configuração
- validation: validação de domínio, normalização de URL e deduplicação
- runner: execução de cada ferramenta com status, tempo e stderr próprios
- discovery: descoberta de subdomínios e validação de hosts ativos
- crawling: rastreamento de URLs
- analysis: análise dos achados e filtragem por severidade
- reports: relatórios JSON, Markdown e HTML
"""

from modules.config import SCHEMA_VERSION

__all__ = ["SCHEMA_VERSION"]
