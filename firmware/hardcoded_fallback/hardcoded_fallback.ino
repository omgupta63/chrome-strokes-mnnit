// -------- Motor Driver Pins (L298N on Arduino Uno) --------
const int IN1 = 2;
const int IN2 = 3;
const int IN3 = 4;
const int IN4 = 5;

const int ENA = 6;   // Left motor enable (PWM)
const int ENB = 9;   // Right motor enable (PWM)

// -------- Segment Distance (EDIT THIS FOR CALIBRATION & GRID SIZE) --------
float x = 25.0;      // Uniform grid segment length in cm (default: 25 cm)

// -------- Calibrated Constants (Tuned for Cloth Arena) --------
const int SPEED_LEFT    = 85;                   // Base straight left PWM (0 - 255)
const int SPEED_RIGHT   = 95;                   // Boosted +10 PWM to stop rightward drift
const int TURN_SPEED    = 155;                  // High-torque pivot speed for cloth
const int TURN_KICK_PWM = 210;                  // Brief startup pulse to break static friction
const int TURN_KICK_MS  = 40;                   // Kickstart duration (ms)

const float MS_PER_CM      = 31.5;                  // Cloth-calibrated ms per cm
const int MOVE_X_MS        = (int)(x * MS_PER_CM);  // Auto-calculated forward duration
const int TURN_LEFT_90_MS  = 510;                   // Calibrated 90° left turn (ms)
const int TURN_RIGHT_90_MS = 515;                   // Calibrated 90° right turn (ms)
const int TURN_180_MS      = 980;                   // Calibrated 180° turn (ms)

const int SEGMENT_PAUSE_MS = 500;                   // Pause after each straight segment
const int TURN_PAUSE_MS    = 350;                   // Pause after each turn
const int START_DELAY_MS   = 5000;                  // 5 seconds to place robot on start mark

// -------- Hardcoded Path Array (Paste Solver Output Here) --------
// Current array: 9-node competition pattern (Left endpoint -> Bottom endpoint)
const char* PATH[] = {"S", "L", "R", "R", "L", "R", "R", "L", "F"};
const int PATH_LEN = sizeof(PATH) / sizeof(PATH[0]);

// -------- Motor Primitives --------
void stopCar() {
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, LOW);
  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
}

void moveForward() {
  digitalWrite(IN1, HIGH);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, HIGH);
  digitalWrite(IN4, LOW);
  analogWrite(ENA, SPEED_LEFT);
  analogWrite(ENB, SPEED_RIGHT);
  delay(MOVE_X_MS);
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

// -------- Execute Hardcoded Path --------
void runPath() {
  for (int i = 0; i < PATH_LEN; i++) {
    String cmd = PATH[i];
    Serial.print("Step ");
    Serial.print(i);
    Serial.print(": ");
    Serial.println(cmd);

    if (cmd == "S") {
      delay(500);
      moveForward();
    } else if (cmd == "SF") {
      moveForward();
    } else if (cmd == "R") {
      turnRight90();
      moveForward();
    } else if (cmd == "L") {
      turnLeft90();
      moveForward();
    } else if (cmd == "SB") {
      turnBack180();
      moveForward();
    } else if (cmd == "F") {
      stopCar();
      Serial.println("Pattern complete!");
      break;
    }
  }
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

  delay(START_DELAY_MS);
  runPath();
}

void loop() {
  // Runs once; press Arduino RESET button to re-run
}
