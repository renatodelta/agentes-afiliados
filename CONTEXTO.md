# Projeto: Agentes Afiliados (Amazon & Shopee)

## 1. Objetivo Central
Construir um site/blog de conteúdo útil que analisa os **produtos mais vendidos na Amazon e Shopee** com foco nas **reclamações reais e dúvidas dos compradores**, transformando esses dados em guias de decisão, comparativos e recomendações honestas para monetizar com links de afiliado.

**Princípio-chave:** Em vez de um blog genérico de "achadinhos" (que sofre com concorrência e baixa conversão em SEO), o foco é atuar em **linhas de produtos ou nichos onde o comprador pesquisa antes de comprar**.

---

## 2. Estratégia & Abordagem
- **Termômetro de demanda:** Usar os mais vendidos da Amazon e Shopee para validar produtos com alto volume de vendas e muitas avaliações.
- **Mineração de dores:** Focar nas avaliações de **1, 2, 3 e 4 estrelas** para identificar defeitos crônicos, problemas de compatibilidade, limitações reais e erros comuns de uso.
- **Conversão dupla (Anti-Arrependimento):**
  - Mostrar para quem o Produto A serve e para quem **não** serve.
  - Quando o Produto A tiver um defeito relevante, recomendar logo abaixo a **Alternativa B** que resolve aquele ponto (ambos com link de afiliado).
- **Diferenciação (SEO):** Incluir dados concretos (frequência das queixas), tabelas comparativas objetivas e, quando possível, micro-ferramentas/calculadoras/quizzes ligados ao nicho.

---

## 3. Nichos Candidatos Levantados
1. **Casa Inteligente e Automação** (fechaduras digitais, interruptores Wi-Fi, câmeras, sensores, Alexa) — alta dúvida de compatibilidade; equipamento principal na Amazon + sensores/acessórios na Shopee.
2. **Home Office, Ergonomia e Setup** (cadeiras ergonômicas, suportes articulados, luminárias, teclados, hubs) — ticket médio alto e busca detalhada antes da compra.
3. **Eletroportáteis, Cozinha Prática e Café** (air fryers, cafeteiras, moedores, acessórios) — alto giro + ecossistema de consumíveis.
4. **Limpeza Moderna e Organização** (robôs aspiradores, aspiradores verticais, lavadoras, organizadores).
5. **Pet Tech e Cuidados com Pets** (fontes, comedouros automáticos, máquinas de tosa, rastreadores).

*(Evitar para SEO puro: celulares/notebooks top de linha pela baixa margem e concorrência pesada; moda/maquiagem genérica que converte melhor em vídeo curto).*

---

## 4. Arquitetura Inicial dos Agentes (Pipeline)
1. **Agente Coletor / Filtrador:** Recebe os produtos-alvo da categoria e reúne metadados + amostra de avaliações (priorizando 1 a 4 estrelas).
2. **Agente Analista de Reclamações:** Agrupa queixas por categoria (durabilidade, bateria, tamanho real, compatibilidade, ruído), estima frequência e separa **defeito real do produto** de **erro de uso do comprador**.
3. **Agente Redator / Estruturador:** Gera o conteúdo prático (veredito rápido, principais problemas relatados, comparativo com alternativas da mesma linha, FAQ baseado em dúvidas reais).
4. **Agente Revisor (Qualidade & Compliance):** Remove clichês de IA, confere estrutura e valida regras de afiliados.

---

## 5. Cuidados Obrigatórios (Técnicos e Compliance)
- **Coleta de dados:** Evitar *scraping* agressivo direto (gera bloqueio/CAPTCHA e viola Termos de Serviço). Priorizar APIs oficiais (ex.: Amazon PA-API) ou fluxo semi-automático controlado.
- **Conteúdo:** Nunca copiar avaliações palavra por palavra; sempre sintetizar e analisar padrões.
- **Regras da Amazon:** Não fixar preços estáticos no HTML; usar atributos corretos nos links (`target="_blank"` e `rel="sponsored noopener noreferrer"`).
- **SEO / Google:** Evitar publicação em massa sem revisão ("Scaled Content Abuse"). Priorizar qualidade, tabelas comparativas e revisão humana rápida antes de publicar.

---

## 6. Decisões Definidas (MVP)
- **Nicho Piloto:** Casa Inteligente e Automação (fechaduras digitais, interruptores Wi-Fi/Zigbee, câmeras, sensores, Alexa).
- **Estratégia de Divulgação:** Blog/Site focado em SEO como motor principal (guias anti-arrependimento, comparativos e FAQ) + roteiros curtos derivados para redes sociais (Reels/TikTok/Shorts).
- **Stack dos Agentes:** Python (pipeline modular com schemas estruturados via Pydantic) gerando saídas em Markdown + JSON (prontas para qualquer gerador estático/blog + roteiros).

---

## 7. Próximos Passos
1. Definir o **formato de entrada dos dados** dos produtos e avaliações (MVP semi-automático em JSON/CSV vs. integração com APIs oficiais).
2. Estruturar o **pipeline Python dos agentes** (Coletor/Normalizador → Analista de Reclamações → Redator [Artigo + Roteiro Curto] → Revisor de Qualidade & Compliance).
3. Definir a **arquitetura do site/blog** (ex.: Astro, Next.js, Hugo ou WordPress) e o template padrão dos artigos com links de afiliado Amazon (`tag=calculadora02-20` ou tag específica do novo projeto) e Shopee.
