# Agentes Afiliados (Amazon & Shopee)

Pipeline modular em Python que transforma avaliações reais (1 a 4 estrelas) em **guias práticos de pré-compra para SEO** e **roteiros curtos para redes sociais**.

## Estrutura
- `src/agentes_afiliados/agents/coletor.py`: normaliza entrada, prioriza notas 1–4 e injeta parâmetros de afiliado.
- `src/agentes_afiliados/agents/analista.py`: agrupa queixas e separa defeito real de erro de uso.
- `src/agentes_afiliados/agents/redator.py`: gera artigo SEO em Markdown + roteiro curto.
- `src/agentes_afiliados/agents/revisor.py`: valida compliance (sem preços estáticos, links com `target="_blank"` e `rel="sponsored noopener noreferrer"`, sem clichês).

## Instalação rápida
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

## Como rodar
Modo demonstração offline (sem gastar tokens de API):
```powershell
$env:PYTHONPATH="src"; python -m agentes_afiliados.pipeline --input data/exemplos/casa_inteligente_interruptor.json --mock
```

Modo real com Gemini API (configure `GEMINI_API_KEY` no `.env`):
```powershell
$env:PYTHONPATH="src"; python -m agentes_afiliados.pipeline --input data/exemplos/casa_inteligente_interruptor.json
```

## Testes
```powershell
pytest
```

## Automação em Lote (Importação + Fila + Exportação para Blog)
1. Importar produtos de um CSV (use [data/modelos/produtos_modelo.csv](data/modelos/produtos_modelo.csv) como modelo) ou de um `.txt` bruto para `data/fila/`:
```powershell
$env:PYTHONPATH="src"; python -m agentes_afiliados.automator importar-csv --arquivo data/modelos/produtos_modelo.csv
$env:PYTHONPATH="src"; python -m agentes_afiliados.automator importar-texto --arquivo meu_produto.txt
```
2. Rodar toda a fila automaticamente (gera artigos + roteiros, exporta aprovados com frontmatter YAML para `output/blog/` e move os processados para `data/processados/`):
```powershell
$env:PYTHONPATH="src"; python -m agentes_afiliados.automator rodar-fila
```
3. Buscar ofertas e gerar links curtos pela Shopee Affiliate Open API (requer `SHOPEE_APP_ID` e `SHOPEE_APP_SECRET` no `.env`):
```powershell
$env:PYTHONPATH="src"; python -m agentes_afiliados.automator shopee-buscar --termo "fechadura digital" --limite 5
```
