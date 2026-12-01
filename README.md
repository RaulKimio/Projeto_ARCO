# Projeto ARCO — MediControl

O **MediControl** é um projeto interdisciplinar que combina Arduino e Python para cadastrar horários de medicamentos e emitir lembretes. A interface permite adicionar, alterar, listar e excluir medicamentos. Os dados são salvos localmente em SQLite.

## Arquivos do projeto

- `medi_control.py`: interface desktop, agenda, som e comunicação serial.
- `sketch_nov27a/sketch_nov27a.ino`: código do Arduino para LCD, LED e botões.
- `requirements.txt`: dependência Python usada para comunicação serial.
- `medicontrol.db`: banco criado automaticamente ao abrir o programa. Ele fica apenas no computador e não deve ser enviado ao GitHub.

## O que o sistema faz

1. Cadastra um medicamento e um horário diário no formato `HH:MM`.
2. Permite alterar ou excluir itens cadastrados.
3. Quando chega o horário, o computador toca o alarme e envia `INICIAR` ao Arduino.
4. O LED pisca enquanto o Arduino aguarda uma ação nos botões.
5. **Confirmar** encerra o alerta atual.
6. **Adiar** encerra o alerta atual e o programa volta a tocar e piscar após 30 segundos. O horário cadastrado permanece igual.

O programa precisa permanecer aberto para verificar os horários. O LCD do sketch atual mostra o texto fixo “Medicamento A”; o nome cadastrado aparece na interface do computador.

## Componentes e ligações

O sketch usa um Arduino Uno ou compatível, um LCD 16×2, um LED e dois botões:

| Componente | Pino do Arduino | Observação |
|---|---:|---|
| LCD RS | 12 | Conforme `LiquidCrystal lcd(12, 11, 5, 4, 3, 2)` |
| LCD Enable | 11 | |
| LCD D4, D5, D6, D7 | 5, 4, 3, 2 | |
| LED de alerta | 8 | Ativo em LOW: HIGH apagado, LOW aceso |
| Botão Confirmar | 6 | Usa `INPUT_PULLUP`; botão entre o pino e GND |
| Botão Adiar | 7 | Usa `INPUT_PULLUP`; botão entre o pino e GND |

O sketch controla um único LED de alerta. Não é necessário usar um segundo LED.

## Requisitos

- Windows com Python instalado.
- Arduino Uno ou placa compatível e Arduino IDE.
- Cabo USB para a comunicação serial.
- PySerial. Tkinter e SQLite fazem parte da instalação padrão do Python para Windows.

## Instalação e execução

Abra o terminal na pasta do projeto e instale a dependência:

```powershell
py -m pip install -r requirements.txt
```

Abra `sketch_nov27a/sketch_nov27a.ino` na Arduino IDE, selecione a placa e a porta corretas e envie o sketch. Antes de enviar, feche o MediControl e o Monitor Serial da IDE, pois eles podem manter a porta ocupada.

Depois, conecte o Arduino e execute a interface:

```powershell
py medi_control.py
```

A configuração atual usa **COM8 a 9600 baud**. Se o Arduino aparecer em outra porta, altere `PORTA_SERIAL` no início de `medi_control.py`.

## Comunicação serial

- Computador → Arduino: `INICIAR`
- Arduino → computador: `ALERTA`, `CONFIRMADO` e `ADIADO`

Se a IDE mostrar “Acesso negado” ao abrir a porta COM8, feche o MediControl e qualquer Monitor ou Plotter Serial e tente enviar o sketch novamente.

## Banco de dados e privacidade

O banco `medicontrol.db` é criado na pasta de execução e mantém os medicamentos cadastrados entre aberturas do programa. O arquivo está listado no `.gitignore` para evitar publicar dados pessoais por engano.
