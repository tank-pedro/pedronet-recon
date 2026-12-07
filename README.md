# pedronet-recon

Projeto de estudo da PedroNet, criado por PedroNet (tank-pedro).

Este projeto organiza as melhores ferramentas públicas de recon em um único fluxo de estudo: **subfinder**, **httpx**, **katana** e **nuclei**.

## O que este projeto faz

O script `pedronet_recon.py` orquestra as ferramentas públicas de recon:

1. **subfinder** — encontra subdomínios de um domínio.
2. **httpx** — verifica quais subdomínios estão ativos (alive).
3. **katana** — rastreia (crawl) os endereços ativos e descobre URLs.
4. **nuclei** — verifica vulnerabilidades conhecidas com templates públicos.

Os resultados são salvos em JSON.

## Uso somente em alvos autorizados

**Use apenas em alvos autorizados, com autorização por escrito.**

Nunca teste sem permissão. Reconhecimento e testes de segurança sem autorização podem ser ilegais e causar danos. Antes de executar qualquer varredura, confirme que você tem autorização por escrito do responsável pelo alvo.

## Modo de exemplo

O projeto inclui dados de exemplo inventados. Use o modo `--exemplo` para estudar o fluxo sem fazer nenhuma varredura na rede:

```bash
python pedronet_recon.py --exemplo
```

No modo `--exemplo`, o script usa apenas dados inventados e não faz nenhuma varredura na rede.

## Exemplo de uso real (somente com autorização)

```bash
python pedronet_recon.py exemplo-inventado.lab
```

Veja também `exemplos.md` e `resultado-exemplo.json`, que contêm dados de exemplo inventados.

## Arquivos

- `pedronet_recon.py` — ferramenta de linha de comando (CLI) em Python.
- `requirements.txt` — ferramentas externas necessárias.
- `exemplos.md` — guia com comandos de exemplo.
- `resultado-exemplo.json` — saída de exemplo inventada.

## Aviso

Este é um projeto de estudo. Os dados de exemplo são inventados e não correspondem a nenhum sistema real.
