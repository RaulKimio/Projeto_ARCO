#include <LiquidCrystal.h>

LiquidCrystal lcd(12, 11, 5, 4, 3, 2);

const int ledVermelho = 8;
const int confirmar = 6;
const int adiar = 7;

bool alarmeAtivo = false;
bool estadoLed = false;
bool mostrarResultado = false;
unsigned long ultimoPisca = 0;
unsigned long resultadoAte = 0;
String comandoSerial = "";

void setup() {
  Serial.begin(9600);
  lcd.begin(16, 2);

  pinMode(ledVermelho, OUTPUT);
  pinMode(confirmar, INPUT_PULLUP);
  pinMode(adiar, INPUT_PULLUP);
  digitalWrite(ledVermelho, HIGH);

  lcd.print("MediControl");
  lcd.setCursor(0, 1);
  lcd.print("Sistema iniciado");
  delay(2000);
  lcd.clear();
}

void loop() {
  lerComandosDoComputador();

  if (alarmeAtivo) {
    piscarLed();
    verificarBotoes();
  } else {
    // Mantém o LED apagado enquanto não houver um alerta ativo.
    digitalWrite(ledVermelho, HIGH);
  }

  if (mostrarResultado && millis() >= resultadoAte) {
    lcd.clear();
    mostrarResultado = false;
  }
}

void lerComandosDoComputador() {
  while (Serial.available() > 0) {
    char caractere = Serial.read();

    if (caractere == '\n' || caractere == '\r') {
      comandoSerial.trim();
      if (comandoSerial == "INICIAR" && !alarmeAtivo) {
        iniciarAlarme();
      }
      comandoSerial = "";
    } else {
      comandoSerial += caractere;
    }
  }
}

void iniciarAlarme() {
  alarmeAtivo = true;
  mostrarResultado = false;
  estadoLed = true;
  digitalWrite(ledVermelho, LOW);
  ultimoPisca = millis();

  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("Medicamento A");
  lcd.setCursor(0, 1);
  lcd.print("Tomar agora!");
  Serial.println("ALERTA");
}

void piscarLed() {
  if (millis() - ultimoPisca >= 500) {
    ultimoPisca = millis();
    estadoLed = !estadoLed;
    digitalWrite(ledVermelho, estadoLed ? LOW : HIGH);
  }
}

void verificarBotoes() {
  if (digitalRead(confirmar) == LOW) {
    delay(30);
    if (digitalRead(confirmar) == LOW) {
      alarmeAtivo = false;
      digitalWrite(ledVermelho, HIGH);
      Serial.println("CONFIRMADO");

      lcd.clear();
      lcd.print("Dose confirmada!");
      lcd.setCursor(0, 1);
      lcd.print("Registrado");
      mostrarResultado = true;
      resultadoAte = millis() + 2500;
      aguardarSoltarBotoes();
    }
  } else if (digitalRead(adiar) == LOW) {
    delay(30);
    if (digitalRead(adiar) == LOW) {
      alarmeAtivo = false;
      digitalWrite(ledVermelho, HIGH);
      Serial.println("ADIADO");

      lcd.clear();
      lcd.print("Dose adiada");
      lcd.setCursor(0, 1);
      lcd.print("Volta em 30 seg");
      mostrarResultado = true;
      resultadoAte = millis() + 2500;
      aguardarSoltarBotoes();
    }
  }
}

void aguardarSoltarBotoes() {
  while (digitalRead(confirmar) == LOW || digitalRead(adiar) == LOW) {
    delay(10);
  }
}

