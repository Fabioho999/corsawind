# PostureScan AI

Módulo do **RunMotion AI** para análise postural a partir de fotografias.

O PostureScan AI recebe fotos posturais em quatro vistas (anterior, posterior, lateral
direita e lateral esquerda), detecta os landmarks corporais com **MediaPipe Pose**,
calcula assimetrias e ângulos posturais, gera imagens anotadas e produz um relatório
completo em **PDF**.

> ⚠️ **Aviso importante:** este módulo é uma ferramenta de triagem visual.
> Todas as medidas são **estimadas por imagem 2D** e **não constituem diagnóstico
> médico**. Os achados são descritos com linguagem sugestiva ("assimetria sugestiva",
> "padrão compatível com") e **necessitam correlação com avaliação física presencial**
> realizada por profissional de saúde habilitado.

## Stack

| Camada | Tecnologia |
|---|---|
| Frontend | React + Vite |
| Backend | Python + FastAPI |
| Visão computacional | OpenCV + MediaPipe Pose |
| Banco de dados | SQLite (SQLAlchemy) |
| Relatório | PDF (ReportLab) |

## Arquitetura de pastas

```
posturescan/
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── posturescan.db            # criado automaticamente (SQLite)
│   ├── storage/                  # criado automaticamente
│   │   ├── uploads/              # fotos originais enviadas
│   │   ├── annotated/            # imagens anotadas geradas
│   │   ├── reports/              # relatórios PDF gerados
│   │   └── models/               # modelo .task do MediaPipe (auto-download)
│   └── app/
│       ├── main.py               # aplicação FastAPI (CORS, rotas, arquivos estáticos)
│       ├── config.py             # caminhos, vistas, orientações de padronização
│       ├── database.py           # engine/sessão SQLAlchemy (SQLite)
│       ├── models.py             # ORM: Patient, Exam, Photo
│       ├── schemas.py            # schemas Pydantic
│       ├── routers/
│       │   ├── patients.py       # CRUD de pacientes
│       │   └── exams.py          # exames, upload por vista, análise, relatório PDF
│       └── services/
│           ├── pose_detection.py # detecção de landmarks (MediaPipe Pose)
│           ├── posture_analysis.py # cálculo das métricas posturais
│           ├── annotation.py     # desenho de pontos, linhas e ângulos (OpenCV)
│           └── pdf_report.py     # geração do relatório PDF (ReportLab)
└── frontend/
    ├── package.json
    ├── vite.config.js            # dev server + proxy /api e /files → :8000
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx               # fluxo: paciente → upload 4 vistas → análise → PDF
        ├── api.js                # cliente HTTP da API
        ├── styles/app.css
        └── components/
            ├── Guidelines.jsx    # orientações de padronização do exame
            ├── PatientForm.jsx   # dados do paciente + observações clínicas
            ├── PhotoUploader.jsx # upload/substituição da foto de cada vista
            └── Results.jsx       # imagens anotadas + tabela de métricas
```

## Como rodar

### 1. Backend (FastAPI)

Requer **Python 3.10+** (testado com 3.11).

```bash
cd posturescan/backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000
- Documentação interativa (Swagger): http://localhost:8000/docs

O banco SQLite (`posturescan.db`) e as pastas de armazenamento são criados
automaticamente na primeira execução.

**Modelo do MediaPipe:** o projeto usa a Tasks API do MediaPipe
(`PoseLandmarker`, modelo *heavy*). O arquivo `.task` (~30 MB) é baixado
automaticamente na primeira análise para `storage/models/`. Em ambientes sem
internet, baixe manualmente
[pose_landmarker_heavy.task](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task)
e salve em `backend/storage/models/pose_landmarker_heavy.task`.

**Servidores Linux sem interface gráfica:** o MediaPipe carrega bibliotecas
OpenGL mesmo em modo CPU. Se aparecer o erro `libGLESv2.so.2: cannot open
shared object file`, instale:

```bash
sudo apt-get install -y libgl1 libgles2 libegl1
```

### 2. Frontend (React + Vite)

Requer **Node.js 18+**.

```bash
cd posturescan/frontend
npm install
npm run dev
```

Acesse http://localhost:5173. O dev server do Vite faz proxy de `/api` e `/files`
para o backend na porta 8000.

## Fluxo de uso

1. **Cadastro** — informe nome, data de nascimento, sexo e observações clínicas.
2. **Padronização** — siga as orientações exibidas na tela:
   - fundo liso e uniforme;
   - câmera na altura da pelve ou do umbigo;
   - paciente em posição ortostática;
   - pés visíveis e descalços;
   - corpo inteiro enquadrado;
   - boa iluminação.
3. **Upload** — envie uma foto para cada vista (anterior, posterior, lateral direita,
   lateral esquerda). É possível substituir qualquer foto antes da análise.
4. **Análise** — o backend detecta os landmarks (MediaPipe Pose), calcula as métricas
   e gera as imagens anotadas.
5. **Relatório** — baixe o PDF com dados do paciente, fotos, imagens anotadas,
   tabela de achados, observações, limitações e aviso legal.

## Métricas calculadas

**Vistas anterior e posterior (frontais):**
- Diferença de altura entre ombros (ângulo e % da altura corporal visível)
- Diferença de altura entre quadris (obliquidade pélvica aparente)
- Inclinação da cabeça (linha bi-auricular vs. horizontal)
- Inclinação do tronco (linha média ombros-quadris vs. vertical)
- Assimetria de joelhos
- Alinhamento tornozelo-joelho-quadril (desvio do joelho, cada lado)
- Deslocamento do centro corporal aproximado

**Vistas laterais:**
- Anteriorização da cabeça (linha orelha-ombro vs. vertical)
- Projeção do ombro sobre o quadril
- Inclinação do tronco no plano sagital
- Inclinação pélvica aparente (estimativa indireta pelo segmento quadril-joelho)
- Deslocamento do centro corporal em relação à linha de prumo do tornozelo

Cada métrica recebe uma classificação em três níveis, sempre com linguagem
não diagnóstica:

- `dentro da variação esperada`
- `assimetria leve sugestiva`
- `assimetria moderada sugestiva — necessita correlação com avaliação física`

Os limiares são **aproximados e não validados clinicamente** — servem apenas para
priorizar achados visuais na triagem.

## Endpoints principais

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/exams/guidelines` | Orientações de padronização e vistas aceitas |
| `POST` | `/api/patients` | Cadastrar paciente |
| `GET` | `/api/patients` | Listar pacientes |
| `POST` | `/api/exams` | Criar exame para um paciente |
| `POST` | `/api/exams/{id}/photos/{vista}` | Upload da foto de uma vista (multipart) |
| `POST` | `/api/exams/{id}/analyze` | Rodar detecção, métricas e anotação |
| `GET` | `/api/exams/{id}` | Consultar exame com resultados |
| `GET` | `/api/exams/{id}/report` | Gerar/baixar o relatório PDF |
| `DELETE` | `/api/exams/{id}` | Excluir exame e arquivos associados |
| `GET` | `/files/...` | Fotos originais e imagens anotadas |

Vistas aceitas: `anterior`, `posterior`, `lateral_direita`, `lateral_esquerda`.

## Limitações conhecidas (MVP)

- Medidas dependem fortemente da padronização da foto (rotação do corpo em relação
  à câmera altera os ângulos).
- A detecção de landmarks tem margem de erro com roupas largas, cabelos soltos ou
  fundo não uniforme.
- A inclinação pélvica é uma estimativa indireta — a medida real exige palpação de
  referências ósseas.
- Sem autenticação/controle de acesso (não usar com dados reais de pacientes em
  produção sem adequação à LGPD).
- Análise síncrona: fotos grandes podem levar alguns segundos por vista.
