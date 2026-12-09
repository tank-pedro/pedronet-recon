# Relatório PedroNet Recon — lab.pedronet.local

- **Data de coleta:** 2026-12-09T11:00:00+00:00
- **Versão do esquema:** 2.0.0
- **Subdomínios:** 2
- **Hosts ativos:** 1
- **URLs rastreadas:** 2
- **Achados:** 2

## Resumo por severidade

- critical: 0
- high: 1
- medium: 1
- low: 0
- info: 0

## Achados

### Cabeçalho de segurança ausente
- **Severidade:** high
- **URL afetada:** https://app.lab.pedronet.local/
- **Template:** http/missing-security-headers
- **Evidência:** X-Frame-Options ausente na resposta
- **Origem:** nuclei
- **Recomendação:** Corrigir com prioridade, aplicar o patch ou a mitigação e retestar.

### Certificado TLS próximo do vencimento
- **Severidade:** medium
- **URL afetada:** https://lab.pedronet.local/
- **Template:** ssl/tls-version
- **Evidência:** certificado válido por menos de 30 dias
- **Origem:** nuclei
- **Recomendação:** Planejar a correção no próximo ciclo e registrar o risco aceito, se houver. Revisar a configuração de TLS e os certificados.

## Etapas

- subfinder: ok (saída 0, 1.5s, 2 resultados)
- httpx: ok (saída 0, 2.1s, 1 resultados)
- katana: ok (saída 0, 3.0s, 2 resultados)
- nuclei: ok (saída 0, 4.2s, 2 resultados)

## Aviso

Use apenas em escopos autorizados. Os achados devem ser validados pela equipe responsável antes de qualquer correção.
