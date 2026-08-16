# Checklist Diário de Viatura

Aplicação web (Python/Flask) para controlar o checklist diário de equipamentos
da viatura: mostra se está **completa** ou **faltando materiais**, e — para
cada item faltante — quem retirou (nome e matrícula) e com quem o material
está no momento. É responsiva: funciona bem tanto no computador quanto no
celular.

## Como rodar

```bash
cd viatura_app
pip install -r requirements.txt
python app.py
```

Acesse **http://localhost:5000** no navegador (ou pelo celular, trocando
`localhost` pelo IP da máquina na mesma rede, ex: `http://192.168.0.10:5000`).

Na primeira execução o banco `viatura.db` (SQLite) é criado automaticamente,
com um checklist de exemplo baseado no que você enviou (Frota 3313,
15/08/2026, com "Cabo 16mm Multi" faltante).

## Funcionalidades

- **Novo checklist** (`/novo`): formulário com data, frota/SKY, calendário,
  CT medidores, turno, hora de apresentação, responsável (nome + matrícula)
  e um interruptor para cada equipamento (presente/faltante).
- **Lista de checklists** (`/`): mostra todos os checklists com o selo
  "Viatura completa" ✅ ou "N faltante(s)" ⚠️.
- **Detalhe do checklist** (`/checklist/<id>`): lista completa dos
  equipamentos e, para cada item faltante, permite registrar quem retirou
  (nome/matrícula) e com quem o material está (nome/matrícula), com botão
  para marcar como devolvido.
- **Materiais em aberto** (`/materiais`): visão geral de tudo que está fora
  da viatura no momento, de qualquer checklist, com opção de marcar devolução.

## Estrutura

```
viatura_app/
├── app.py              # rotas Flask
├── database.py         # schema SQLite + lista padrão de equipamentos
├── requirements.txt
├── static/style.css
└── templates/
    ├── base.html
    ├── index.html
    ├── novo_checklist.html
    ├── checklist_detail.html
    └── materiais_status.html
```

## Personalizar a lista de equipamentos

Edite a lista `EQUIPAMENTOS_PADRAO` em `database.py` — ela é usada tanto no
formulário de novo checklist quanto na seed inicial.

## Colocar em produção / acesso pela equipe

Para múltiplos usuários acessando ao mesmo tempo pela rede, rode com um
servidor WSGI (ex: `gunicorn -w 4 -b 0.0.0.0:5000 app:app`) em vez de
`python app.py`, que é apenas para desenvolvimento/testes.
