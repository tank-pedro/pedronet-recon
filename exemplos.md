# Exemplos — PedroNet Recon

Guia em português com comandos de exemplo para as ferramentas públicas de recon usadas neste projeto: **subfinder**, **httpx**, **katana** e **nuclei**.

> **Atenção:** use os comandos abaixo somente em alvos autorizados, com autorização por escrito. Nunca teste sem permissão.
>
> O domínio usado neste guia é **inventado**: `exemplo-inventado.lab`. Ele não corresponde a nenhum sistema real.

## Domínio de exemplo (inventado)

```text
exemplo-inventado.lab
```

## Fluxo completo com o orquestrador

O jeito recomendado é usar o orquestrador modular, que executa as quatro ferramentas em ordem e gera os relatórios em JSON, Markdown e HTML:

```bash
cp config.example.yaml config.yaml
python pedronet_recon.py exemplo-inventado.lab --config config.yaml
```

Revisar o plano sem executar nada:

```bash
python pedronet_recon.py exemplo-inventado.lab --dry-run
```

Executar sem nenhuma chamada externa (modo de testes):

```bash
python pedronet_recon.py exemplo-inventado.lab --offline --sem-confirmacao
```

Executar somente uma etapa:

```bash
python pedronet_recon.py exemplo-inventado.lab --apenas nuclei
```

Saídas geradas em `resultados/`: `relatorio.json`, `relatorio.md` e `relatorio.html`. Exemplos dessas saídas, gerados apenas no ambiente de laboratório, estão em `exemplos/relatorio-exemplo.md`, `exemplos/relatorio-exemplo.html` e `resultado-exemplo.json`.

## 1. subfinder — encontrar subdomínios

Encontra subdomínios do domínio de exemplo:

```bash
subfinder -d exemplo-inventado.lab -silent
```

Salvar a lista em um arquivo:

```bash
subfinder -d exemplo-inventado.lab -silent -o subdominios.txt
```

Saída inventada de exemplo:

```text
www.exemplo-inventado.lab
api.exemplo-inventado.lab
blog.exemplo-inventado.lab
```

## 2. httpx — verificar quais estão ativos

Verifica quais subdomínios respondem (estão ativos):

```bash
httpx -l subdominios.txt -silent
```

Ou diretamente a partir da saída do subfinder:

```bash
subfinder -d exemplo-inventado.lab -silent | httpx -silent
```

Salvar os ativos em um arquivo:

```bash
httpx -l subdominios.txt -silent -o ativos.txt
```

## 3. katana — rastrear e descobrir URLs

Rastreia os endereços ativos e descobre URLs:

```bash
katana -list ativos.txt -silent
```

Rastrear um único endereço de exemplo:

```bash
katana -u https://www.exemplo-inventado.lab -silent
```

## 4. nuclei — verificar vulnerabilidades conhecidas

Verifica vulnerabilidades conhecidas com templates públicos, a partir das URLs descobertas:

```bash
nuclei -list urls.txt -silent -severity low,medium,high,critical
```

Ou a partir de um único endereço de exemplo:

```bash
nuclei -u https://www.exemplo-inventado.lab -silent
```

Atualizar os templates do nuclei antes de executar:

```bash
nuclei -update-templates
```

## Testes

```bash
python -m pytest tests -q
```
