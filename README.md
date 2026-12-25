# MoneyTrack

Aplicativo desktop de controle financeiro pessoal, feito em Python. O MoneyTrack reúne receitas, despesas, histórico pesquisável e relatórios mensais em uma interface escura, simples e organizada. Os dados ficam em um arquivo JSON local.

## Visão da aplicação

![Ilustração da tela de dashboard do MoneyTrack](assets/screenshots/dashboard.svg)

Imagem ilustrativa do layout, preenchida com valores fictícios.

## Funcionalidades

- Dashboard com saldo, receitas, despesas e quantidade de movimentações.
- Gráficos de receitas e despesas dos últimos seis meses e despesas por categoria.
- Cadastro, edição e exclusão de receitas e despesas.
- Histórico com filtros por tipo, categoria, mês e ano, além de busca por descrição.
- Relatórios por mês com saldo, maior categoria de gasto, movimentações diárias e comparação entre meses.
- Armazenamento local em JSON, criado automaticamente e atualizado com gravação atômica.
- Validação de valores positivos, campos obrigatórios, categorias e datas.
- Formatação de valores em reais (R$).
- Dashboard com seleção mês a mês e indicadores referentes ao período escolhido.
- Exportação de movimentações em CSV compatível com planilhas brasileiras.
- Criação e restauração de cópias de segurança em JSON.
- Orçamentos mensais por categoria, com progresso, saldo restante e alerta de limite excedido.
- Comparação percentual dos indicadores do dashboard com o mês anterior.
- Cadastro com valores em formatos brasileiros (por exemplo, `1.234,56`) e data visual `DD/MM/AAAA`.

## Tecnologias

- Python 3.10 ou superior
- CustomTkinter
- Matplotlib
- JSON e módulos padrão datetime, decimal e unittest

## Instalação

1. Instale o Python 3.10 ou superior.
2. Clone ou baixe este repositório e abra um terminal na pasta do projeto.
3. (Opcional, recomendado) Crie e ative um ambiente virtual:

   Windows PowerShell:

       python -m venv .venv
       .venv\Scripts\Activate.ps1

   macOS ou Linux:

       python3 -m venv .venv
       source .venv/bin/activate

4. Instale as dependências:

       python -m pip install -r requirements.txt

## Como executar

Na pasta do projeto, rode:

    python main.py

Na primeira abertura, o arquivo data/transactions.json é criado automaticamente. Ele guarda as movimentações neste dispositivo. Os limites definidos ficam em data/budgets.json. Use os botões “Backup” e “Restaurar” para criar ou recuperar uma cópia das movimentações. A restauração substitui os dados atuais após confirmação. A exportação CSV fica disponível na tela de Movimentações.

## Testes

Execute os testes dos serviços e relatórios com:

    python -m unittest discover -s tests -v

## Estrutura de pastas

    money-track/
    ├── assets/
    │   └── screenshots/
    ├── data/
    │   └── transactions.json
    ├── src/
    │   ├── interface/
    │   │   ├── app.py
    │   │   ├── charts.py
    │   │   ├── styles.py
    │   │   └── transaction_dialog.py
    │   ├── reports/
    │   │   └── report_service.py
    │   ├── services/
    │   │   └── finance_service.py
    │   ├── storage/
    │   │   └── json_repository.py
    │   └── models.py
    ├── tests/
    ├── main.py
    └── requirements.txt

## Créditos

Projeto criado para estudo, organização financeira pessoal e apresentação de portfólio. Interface, regras e armazenamento foram desenvolvidos para o MoneyTrack.
