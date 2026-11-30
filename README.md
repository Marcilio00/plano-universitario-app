# Plano Universitário em Aplicativos de Transporte

Protótipo desenvolvido para o Trabalho de Conclusão de Curso II de Engenharia de Computação da UEMG, Unidade Ituiutaba.

O protótipo demonstra a viabilidade técnica de um plano de desconto para estudantes universitários em aplicativos de transporte: o estudante comprova o vínculo com a instituição, o plano é ativado, cada viagem recebe o desconto e o motorista recebe o valor integral da tarifa.

## Tecnologias

- Interface: HTML, CSS e JavaScript (static/index.html)
- API: Python com Flask (app.py)
- Banco de dados: SQLite (criado automaticamente ao executar)

## Como executar

Requisitos: Python 3 e Flask.


pip install flask
python app.py


Depois, abra http://127.0.0.1:5000 no navegador.

## Testes


python testes_api.py


O script executa 13 verificações da API, que correspondem ao Quadro 10 da monografia.

## Limitações

- A verificação do vínculo é simulada: usa uma lista fixa de instituições e confere apenas a presença do arquivo do comprovante.
- O desconto de 30% é um valor ilustrativo, definido para demonstrar o cálculo, e não resulta de estudo de custos.
- O protótipo não foi testado com usuários reais.

## Autor

Marcilio Alves de Souza Filho. Orientadora: Profa. Esp. Aurea Messias de Jesus.
