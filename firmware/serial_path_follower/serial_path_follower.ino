// -------- Motor Driver Pins (L298N on Arduino Uno) --------
const int IN1 = 2;
const int IN2 = 3;
const int IN3 = 4;
const int IN4 = 5;

const int ENA = 6;   // Left motor enable (PWM)
const int ENB = 9;   // Right motor enable (PWM)

// -------- Calibrated Constants (Tuned for Wrinkled Cloth Arena) --------
const int SPEED_LEFT    = 85;                   // Straight-line calibrated left PWM
const int SPEED_RIGHT   = 95;                   // +10 PWM trim to eliminate rightward drift
const int TURN_SPEED    = 155;                  // High-torque pivot speed for cloth surface
const int TURN_KICK_PWM = 210;                  // Brief startup torque pulse to break static friction
const int TURN_KICK_MS  = 40;                   // Kickstart pulse duration (ms)

const float MS_PER_CM          = 31.5;          // Cloth-calibrated ms per cm
const float DEFAULT_SEGMENT_CM = 25.0;          // Fallback if a command omits ":dist"
const int TURN_LEFT_90_MS      = 510;           // Calibrated 90° left turn duration (ms)
const int TURN_RIGHT_90_MS     = 515;           // Calibrated 90° right turn duration (ms)
const int TURN_180_MS          = 980;           // Calibrated 180° turn duration (ms)

const int SEGMENT_PAUSE_MS           = 500;     // Pause after each segment to kill inertia
const int TURN_PAUSE_MS              = 350;     // Pause after each pivot to settle
const unsigned long START_DELAY_MS   = 30000UL; // 30 seconds to unplug USB & place car on start

// -------- Serial Command Buffer --------
const int CMD_BUF_SIZE = 384;
char cmdBuf[CMD_BUF_SIZE];
int cmdBufIdx = 0;

// -------- Motor Primitives --------
void stopCar() {
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, LOW);
  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
}

void moveForward(float distCm) {
  if (distCm <= 0.0) {
    return;
  }

  unsigned long moveMs = (unsigned long)(distCm * MS_PER_CM);
  Serial.print("  -> Forward ");
  Serial.print(distCm, 1);
  Serial.print(" cm (");
  Serial.print(moveMs);
  Serial.println(" ms)");

  digitalWrite(IN1, HIGH);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, HIGH);
  digitalWrite(IN4, LOW);
  analogWrite(ENA, SPEED_LEFT);
  analogWrite(ENB, SPEED_RIGHT);
  delay(moveMs);
  stopCar();
  delay(SEGMENT_PAUSE_MS);
}

void pivotWithKick(int in1, int in2, int in3, int in4, int totalMs) {
  digitalWrite(IN1, in1);
  digitalWrite(IN2, in2);
  digitalWrite(IN3, in3);
  digitalWrite(IN4, in4);

  if (totalMs > TURN_KICK_MS) {
    analogWrite(ENA, TURN_KICK_PWM);
    analogWrite(ENB, TURN_KICK_PWM);
    delay(TURN_KICK_MS);

    analogWrite(ENA, TURN_SPEED);
    analogWrite(ENB, TURN_SPEED);
    delay(totalMs - TURN_KICK_MS);
  } else {
    analogWrite(ENA, TURN_SPEED);
    analogWrite(ENB, TURN_SPEED);
    delay(totalMs);
  }

  stopCar();
  delay(TURN_PAUSE_MS);
}

void turnLeft90() {
  pivotWithKick(HIGH, LOW, LOW, HIGH, TURN_LEFT_90_MS);
}

void turnRight90() {
  pivotWithKick(LOW, HIGH, HIGH, LOW, TURN_RIGHT_90_MS);
}

void turnBack180() {
  pivotWithKick(HIGH, LOW, LOW, HIGH, TURN_180_MS);
}

// -------- Parse & Execute "CMD:DIST_CM,..." Stream From Python --------
void executePathString(char* line) {
  Serial.print("Received path: ");
  Serial.println(line);
  Serial.println("Starting in 30 seconds...");
  delay(START_DELAY_MS);

  int step = 0;
  char* token = strtok(line, ",");

  while (token != NULL) {
    while (*token == ' ') token++;

    float distCm = DEFAULT_SEGMENT_CM;
    char* colon = strchr(token, ':');
    if (colon != NULL) {
      *colon = '\0';
      distCm = atof(colon + 1);
    }

    Serial.print("Step ");
    Serial.print(step++);
    Serial.print(": ");
    Serial.print(token);
    Serial.print(" (");
    Serial.print(distCm, 1);
    Serial.println(" cm)");

    if (strcmp(token, "S") == 0) {
      delay(500);
      moveForward(distCm);
    } else if (strcmp(token, "SF") == 0) {
      moveForward(distCm);
    } else if (strcmp(token, "R") == 0) {
      turnRight90();
      moveForward(distCm);
    } else if (strcmp(token, "L") == 0) {
      turnLeft90();
      moveForward(distCm);
    } else if (strcmp(token, "SB") == 0) {
      turnBack180();
      moveForward(distCm);
    } else if (strcmp(token, "F") == 0) {
      stopCar();
      Serial.println("Pattern complete!");
      break;
    }

    token = strtok(NULL, ",");
  }

  stopCar();
  Serial.println("DONE");
}

void setup() {
  Serial.begin(9600);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);
  pinMode(ENA, OUTPUT);
  pinMode(ENB, OUTPUT);
  stopCar();

  delay(200);
  Serial.println("READY");
}

void loop() {
  while (Serial.available() > 0) {
    char c = Serial.read();

    if (c == '\r') {
      continue;
    }

    if (c == '\n') {
      cmdBuf[cmdBufIdx] = '\0';
      if (cmdBufIdx > 0) {
        executePathString(cmdBuf);
      }
      cmdBufIdx = 0;
    } else if (cmdBufIdx < CMD_BUF_SIZE - 1) {
      cmdBuf[cmdBufIdx++] = c;
    }
  }
}
