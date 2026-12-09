# pedronet-recon

Ferramenta profissional da PedroNet para reconhecimento de domínios autorizados, que organiza as melhores ferramentas públicas de recon em um único fluxo: **subfinder**, **httpx**, **katana** e **nuclei**.

> **Uso somente em alvos autorizados.** Use apenas em domínios com autorização por escrito do responsável. Reconhecimento e testes de segurança sem autorização podem ser ilegais e gerar responsabilidade civil e criminal. Nenhuma análise é executada sem autorização prévia.

## Painel

Acompanhe os resultados no [Painel do supercomputador PedroNet](https://tank-pedro.github.io/pedronet-supercomputador/).

## O que esta ferramenta faz

O script `pedronet_recon.py` orquestra as ferramentas públicas de recon:

1. **subfinder** — encontra subdomínios de um domínio.
2. **httpx** — verifica quais subdomínios estão ativos (alive).
3. **katana** — rastreia (crawl) os endereços ativos e descobre URLs.
4. **nuclei** — verifica vulnerabilidades conhecidas com templates públicos.

Os resultados são salvos em JSON, Markdown e HTML, com `schema_version: "2.0.0"`, origem de cada resultado e status de cada etapa.

## Estrutura modular

```text
pedronet_recon.py        # orquestrador: carrega a config, confirma e executa
config.example.yaml      # exemplo de configuração (YAML)
config.example.json      # exemplo de configuração (JSON)
autorizacao.py           # allowlist e registro de consentimento
modules/
  config.py              # carga e validação da configuração
  validation.py          # validação de domínio, normalização de URL, deduplicação
  runner.py              # execução por ferramenta: status, código, tempo, stderr
  discovery.py           # subfinder + httpx
  crawling.py            # katana
  analysis.py            # nuclei, severidade e recomendações defensivas
  reports.py             # relatórios JSON, Markdown (relatorio.md) e HTML (relatorio.html)
tests/                   # testes unitários (validação, parsing e relatórios)
.github/workflows/ci.yml # lint, formato e testes no GitHub Actions
```

## Instalação

Pré-requisitos: Python 3.11 ou superior e as ferramentas externas `subfinder`, `httpx`, `katana` e `nuclei` instaladas no PATH. Sem elas, cada etapa registra `nao_encontrado` e as demais continuam.

### Linux (Debian/Ubuntu)

```bash
git clone https://github.com/tank-pedro/pedronet-recon.git
cd pedronet-recon
sudo apt update && sudo apt install -y python3 python3-pip
pip install -r requirements.txt
# Ferramentas externas (via Go): go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
# e o equivalente para httpx, katana e nuclei.
```

### macOS

```bash
git clone https://github.com/tank-pedro/pedronet-recon.git
cd pedronet-recon
brew install python@3.12
pip install -r requirements.txt
# Ferramentas externas: brew install subfinder httpx katana nuclei
```

### Windows (PowerShell)

```powershell
git clone https://github.com/tank-pedro/pedronet-recon.git
cd pedronet-recon
py -m pip install -r requirements.txt
# Ferramentas externas: instale via Go (go install ...) ou via gerenciador de pacotes,
# e confirme que subfinder, httpx, katana e nuclei estão no PATH.
```

### Desenvolvimento (testes e lint)

```bash
pip install -r requirements-dev.txt
python -m pytest tests -q
ruff check .
ruff format --check .
```

## Configuração

Copie um dos exemplos e ajuste apenas escopos autorizados:

```bash
cp config.example.yaml config.yaml
# ou: cp config.example.json config.json
```

```yaml
schema_version: "2.0.0"
etapas:
  subfinder: true
  httpx: true
  katana: true
  nuclei: true
timeouts:
  subfinder: 300
  httpx: 120
  katana: 600
  nuclei: 900
threads: 10
max_requisicoes_por_minuto: 120
escopo_permitido:
  - lab.pedronet.local
profundidade_rastreamento: 3
severidade_minima: low
```

A configuração habilita ou desabilita cada etapa, define timeouts, threads, escopo permitido, profundidade de rastreamento e severidade mínima. Domínios fora de `escopo_permitido` e fora da allowlist de `autorizacao.py` são bloqueados antes de qualquer execução.

## Uso

```bash
python pedronet_recon.py lab.pedronet.local --config config.yaml
python pedronet_recon.py --dominio lab.pedronet.local --apenas nuclei
python pedronet_recon.py lab.pedronet.local --dry-run
python pedronet_recon.py lab.pedronet.local --offline --sem-confirmacao
```

- `--dry-run`: mostra o plano de execução sem executar nenhuma ferramenta.
- `--offline`: modo totalmente offline, sem ferramentas externas — usado para testes.
- `--sem-confirmacao`: pula a confirmação manual (use apenas em automação autorizada).
- `--apenas`: executa somente uma etapa (`subfinder`, `httpx`, `katana` ou `nuclei`).

Antes da execução real, a ferramenta pede confirmação digitando `CONFIRMAR`. Apenas uma execução por vez é permitida (travamento por arquivo `.pedronet_recon.lock`).

## Relatórios

Cada execução gera, no diretório de saída (padrão `resultados/`):

- `relatorio.json` — resultado bruto versionado (`schema_version`), com subdomínios, hosts, URLs, achados e o status de cada etapa (status, código de saída, tempo, stderr e quantidade de resultados).
- `relatorio.md` — resumo em Markdown com severidade, evidência, URL afetada, template usado, data de coleta e recomendações defensivas.
- `relatorio.html` — o mesmo resumo em HTML.

Exemplos de saída gerados apenas no ambiente de laboratório estão em `exemplos/relatorio-exemplo.md`, `exemplos/relatorio-exemplo.html` e `resultado-exemplo.json`.

## Fluxo de autorização

Nenhuma ferramenta é executada sem autorização. O fluxo é o seguinte:

1. **Obtenha a autorização por escrito** do responsável pelo domínio, com o escopo da análise.
2. **Adicione o domínio à allowlist** em `autorizacao.py`, no conjunto `DOMINIOS_AUTORIZADOS`.
3. **Registre o consentimento** com o comando abaixo, informando domínio, autorizador e escopo:

```bash
python autorizacao.py --dominio exemplo-inventado.lab \
  --autorizador "Nome do responsável" \
  --escopo "Reconhecimento de subdomínios e verificação de ativos"
```

4. **Execute a ferramenta.** A verificação de autorização é o primeiro passo de `pedronet_recon.py`, antes de qualquer ferramenta externa.

Para verificar um domínio antes de executar:

```bash
python autorizacao.py --verificar exemplo-inventado.lab
python autorizacao.py --listar
```

## Allowlist

A allowlist é definida em `autorizacao.py`, no conjunto `DOMINIOS_AUTORIZADOS`, e é a única fonte de domínios autorizados:

- Somente os domínios listados nela podem ser analisados.
- Inicialmente, ela contém apenas o domínio de exemplo do próprio usuário, `exemplo-inventado.lab`, criado pelo `autorizacao.py`.
- Nunca adicione domínios de terceiros sem autorização por escrito do responsável.
- A função `verificar_autorizacao()` normaliza o domínio (remove esquema, caminho e prefixo `www.`) e bloqueia domínios não autorizados.

## Registro de consentimento (`autorizacoes.json`)

Cada autorização concedida é registrada em `autorizacoes.json` pela função `registrar_consentimento()`, com:

- **domínio** — o domínio autorizado;
- **data** — data e hora do registro, em ISO 8601 (UTC);
- **autorizador** — o responsável que concedeu a autorização;
- **escopo** — o escopo autorizado da análise.

O registro documenta a autorização concedida e não a substitui: o domínio também precisa estar na allowlist.

## Segurança

- Allowlist obrigatória em `autorizacao.py` e escopo em `config.yaml`/`config.json`.
- Confirmação manual antes da execução real e modo `--dry-run` para revisar o plano.
- Limites de requisições (`max_requisicoes_por_minuto`), timeouts por ferramenta e número máximo de URLs.
- Modo `--offline` para testes, sem nenhuma chamada externa.
- Nenhum dado sensível é impresso ou armazenado: o stderr registrado é limitado e linhas com credenciais são descartadas.

## Testes e CI

```bash
python -m pytest tests -q
python -m compileall pedronet_recon.py modules tests autorizacao.py
```

O workflow `.github/workflows/ci.yml` executa, em Python 3.11 e 3.12: lint (`ruff check`), formato (`ruff format --check`), testes (`pytest`), validação dos exemplos de configuração e uma execução em modo offline com `--dry-run`.

## Licença

Uso restrito a ambientes e domínios autorizados. Consulte o responsável pelo repositório antes de qualquer uso.
