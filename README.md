# Lista M3U do CineMax (atualização automática)

Este projeto gera uma lista **M3U** a partir do addon Stremio **CineMax**,
pronta para usar no **SS IPTV**, **VLC**, **Kodi** e players compatíveis.

**Fonte de coleta:**  
https://cinemaxcloud.dpdns.org/IRGVWHOZAVlyhTuGvqMPRgek/manifest.json

O GitHub Actions pode regenerar a lista periodicamente (veja o workflow).

## O que a lista contém

- **Canais de TV ao vivo** do catálogo CineMaxTV, agrupados por gênero:
  - `TV • Filmes e Séries`, `TV • Esportes`, `TV • Noticias`, etc.
- Cada item traz o **nome do canal** (`tvg-name`), a **capa/logo** (`tvg-logo`)
  e o link de reprodução (HLS / HTTP).

## Como gerar a lista

### No seu computador (recomendado)

```bash
# Linux / macOS
chmod +x rodar_no_brasil.sh
./rodar_no_brasil.sh

# Windows
rodar_no_brasil.bat
```

O script:

1. Lê o `manifest.json` do addon CineMax.
2. Percorre os catálogos de TV (todos os gêneros).
3. Busca o stream HTTP/HLS de cada canal.
4. Gera o arquivo `playlists/cinemax.m3u`.

### Configurações úteis (`gerar_cinemax.py`)

| Variável         | Padrão | Descrição                                                                 |
|------------------|--------|---------------------------------------------------------------------------|
| `MANIFEST_URL`   | (fixo) | URL do manifest do addon                                                  |
| `INCLUDE_MOVIES` | False  | Se `True`, também tenta catálogos de filmes com URL HTTP direta           |
| `MAX_WORKERS`    | 12     | Paralelismo na coleta de streams                                          |

## Observações importantes

- Os links de TV ao vivo vêm do backend do CineMax e podem expirar ou mudar.
  Rode o gerador novamente para atualizar a lista.
- Filmes do addon costumam usar torrent (`infoHash`); por padrão **não** entram
  na lista M3U (apenas streams com URL `http`/`https`).
- Respeite os termos de uso do serviço e as leis de copyright do seu país.
  Este projeto é apenas uma ferramenta de organização de links públicos.

## Estrutura do repositório

```
cinemax/
├── gerar_cinemax.py          # script principal de coleta
├── playlists/
│   └── cinemax.m3u           # lista gerada
├── rodar_no_brasil.sh        # atalho Linux/macOS
├── rodar_no_brasil.bat       # atalho Windows
└── .github/workflows/
    └── update.yml            # regeneração automática (opcional)
```

## Licença

Uso pessoal / educacional. Os conteúdos pertencem aos respectivos detentores
de direitos.
