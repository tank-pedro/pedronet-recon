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

Os resultados são salvos em JSON.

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

4. **Execute a ferramenta.** A verificação de autorização é o primeiro passo de `pedronet_recon.py`, antes de qualquer ferramenta. Um domínio fora da allowlist é recusado imediatamente, sem nenhuma varredura na rede, e a recusa é registrada em `execucoes.json`.

Para verificar um domínio antes de executar:

```bash
python autorizacao.py --verificar exemplo-inventado.lab
python autorizacao.py --listar
```

## Allowlist

A allowlist é definida em `autorizacao.py`, no conjunto `DOMINIOS_AUTORIZADOS`, e é a única fonte de domínios que podem ser analisados.

- Somente os domínios listados nela podem ser analisados.
- Inicialmente, ela contém apenas o domínio de exemplo do próprio usuário, `exemplo-inventado.lab`, claramente marcado no código como domínio de exemplo. Substitua-o pelo seu próprio domínio autorizado antes de qualquer uso em ambiente real.
- Nunca adicione domínios de terceiros sem autorização por escrito do responsável.
- A função `verificar_autorizacao()` normaliza o domínio (remove esquema, caminho e prefixo `www.`) e bloqueia qualquer domínio fora da allowlist.

## Registro de consentimento (`autorizacoes.json`)

Cada autorização concedida é registrada em `autorizacoes.json` pela função `registrar_consentimento()`, com:

- **domínio** — o domínio autorizado;
- **data** — data e hora do registro, em ISO 8601 (UTC);
- **autorizador** — o responsável que concedeu a autorização;
- **escopo** — o escopo autorizado da análise.

O registro documenta a autorização concedida e não a substitui: o domínio também precisa estar na allowlist para ser analisado. Registros anteriores são preservados; cada novo consentimento é adicionado à lista.

## Limites de execução

- **Máximo de 1 execução por vez.** Enquanto uma execução estiver em andamento, qualquer outra é recusada e a recusa é registrada.
- **Tempo limite por ferramenta.** Cada ferramenta tem um tempo máximo de execução: `subfinder` 300 s, `httpx` 300 s, `katana` 600 s e `nuclei` 900 s. Quando o limite é atingido, a etapa é interrompida e a execução continua com as etapas seguintes.
- **Registro de execuções (`execucoes.json`).** Toda execução — concluída, recusada ou com erro — é registrada com data, domínio, ferramentas utilizadas e resultado, para auditoria.

## Instalação

Pré-requisitos: Python 3.10 ou superior, além das ferramentas externas `subfinder`, `httpx`, `katana` e `nuclei`.

```bash
git clone https://github.com/tank-pedro/pedronet-recon.git
cd pedronet-recon
pip install -r requirements.txt
```

## Uso

```bash
# Mostra o formato de saída com dados de referência, sem varredura na rede
python pedronet_recon.py --exemplo

# Analisa um domínio autorizado (o domínio de exemplo está na allowlist)
python pedronet_recon.py exemplo-inventado.lab

# Analisa um domínio autorizado e salva o resultado em outro arquivo
python pedronet_recon.py exemplo-inventado.lab -o resultado.json
```

## Saída

O resultado é salvo em JSON (padrão: `resultado.json`) com data, domínio, subdomínios, ativos, URLs e achados. Veja o formato em [`exemplos.md`](exemplos.md) e um exemplo de saída em [`resultado-exemplo.json`](resultado-exemplo.json).

## Estrutura do repositório

| Arquivo | Descrição |
| --- | --- |
| `pedronet_recon.py` | Orquestrador do reconhecimento, com verificação de autorização, registro de execuções e limites. |
| `autorizacao.py` | Allowlist de domínios autorizados, verificação de autorização e registro de consentimento. |
| `README.md` | Documentação do repositório. |
| `requirements.txt` | Dependências Python. |
| `exemplos.md` | Exemplos de uso e de saída. |
| `resultado-exemplo.json` | Exemplo de arquivo de resultado. |
| `autorizacoes.json` | Gerado ao registrar consentimentos. |
| `execucoes.json` | Gerado a cada execução, com data, domínio, ferramentas utilizadas e resultado. |

## Segurança e uso responsável

- Analise somente domínios autorizados, com autorização por escrito e dentro do escopo concedido.
- Não inclua neste repositório credenciais, senhas, dados de clientes reais ou documentos pessoais.
- Revise os arquivos de registro (`autorizacoes.json` e `execucoes.json`) antes de compartilhá-los.
- Mantenha as ferramentas externas atualizadas e revise os achados antes de qualquer ação corretiva.
