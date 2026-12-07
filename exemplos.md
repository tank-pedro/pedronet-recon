# Exemplos — PedroNet Recon

Guia em português com comandos de exemplo para as ferramentas públicas de recon usadas neste projeto: **subfinder**, **httpx**, **katana** e **nuclei**.

> **Atenção:** use os comandos abaixo somente em alvos autorizados, com autorização por escrito. Nunca teste sem permissão.
>
> O domínio usado neste guia é **inventado**: `exemplo-inventado.lab`. Ele não corresponde a nenhum sistema real.

## Domínio de exemplo (inventado)

```text
exemplo-inventado.lab
```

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

Salvar as URLs descobertas:

```bash
katana -list ativos.txt -silent -o urls.txt
```

## 4. nuclei — verificar vulnerabilidades conhecidas

Verifica as URLs com templates públicos do nuclei:

```bash
nuclei -list urls.txt -silent
```

Verificar um único endereço de exemplo:

```bash
nuclei -u https://www.exemplo-inventado.lab -silent
```

Salvar os achados em JSON:

```bash
nuclei -list urls.txt -silent -jsonl -o achados.jsonl
```

Atualizar os templates antes de usar:

```bash
nuclei -update-templates
```

## Fluxo completo com o script deste projeto

Sem nenhuma varredura na rede, apenas com dados inventados:

```bash
python pedronet_recon.py --exemplo
```

Fluxo completo em um alvo autorizado (somente com autorização por escrito):

```bash
python pedronet_recon.py exemplo-inventado.lab -o resultado.json
```

O resultado é salvo em JSON. Veja um exemplo inventado em `resultado-exemplo.json`.
