#include <WiFi.h>
#include <WebServer.h>
#include <DHT.h>

// Initial Vars
#define DHTPIN   25
#define DHTTYPE  DHT11

const char* SSID     = ""; // YOUR SSID HERE
const char* PASSWORD = ""; // YOUR PASSWORD HERE

const unsigned long READ_INTERVAL_MS = 2000;
DHT       dht(DHTPIN, DHTTYPE);
WebServer server(80);


String csvData    = "time_s,temperature_c,humidity_pct\n";
float  lastTemp   = NAN;
float  lastHum    = NAN;
int    readingCount = 0;

// Web handler

void handleRoot() {
  String status = (readingCount == 0)
    ? "<p><em>Waiting for first reading...</em></p>"
    : "<p>Temperature: <strong>" + String(lastTemp, 1) + " &deg;C</strong></p>"
      "<p>Humidity: <strong>"    + String(lastHum,  1) + " %</strong></p>"
      "<p>Readings logged: <strong>" + String(readingCount) + "</strong></p>";

  String html =
    "<!DOCTYPE html><html><head>"
    "<meta charset='utf-8'>"
    "<meta http-equiv='refresh' content='5'>"
    "<title>DHT11 Logger</title>"
    "<style>"
    "  body { font-family: sans-serif; max-width: 480px; margin: 40px auto; padding: 0 16px; }"
    "  a.btn { display: inline-block; margin-top: 16px; padding: 10px 20px;"
    "          background: #2962ff; color: #fff; text-decoration: none; border-radius: 4px; }"
    "</style>"
    "</head><body>"
    "<h2>DHT11 Logger</h2>"
    + status +
    "<a class='btn' href='/csv'>Download CSV</a>"
    "</body></html>";

  server.send(200, "text/html", html);
}

void handleCSV() {
  server.sendHeader("Content-Disposition", "attachment; filename=\"experiment.csv\"");
  server.send(200, "text/csv", csvData);
}

void setup() {
  Serial.begin(115200);
  dht.begin();

  // Connect to WiFi
  Serial.print("Connecting to WiFi");
  WiFi.begin(SSID, PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.print("Connected. Open this address in your browser: http://");
  Serial.println(WiFi.localIP());

  // Register routes and start server
  server.on("/",    handleRoot);
  server.on("/csv", handleCSV);
  server.begin();

  delay(2000);
}

void loop() {
  server.handleClient();

  static unsigned long lastRead = 0;
  unsigned long now = millis();

  if (now - lastRead >= READ_INTERVAL_MS) {
    lastRead = now;

    float temp = dht.readTemperature();
    float hum  = dht.readHumidity();

    if (isnan(temp) || isnan(hum)) {
      Serial.println("Warning: bad reading skipped");
      return;
    }

    lastTemp = temp;
    lastHum  = hum;
    readingCount++;

    float elapsed = now / 1000.0;
    csvData += String(elapsed, 1) + ","
             + String(temp,    1) + ","
             + String(hum,     1) + "\n";

    // Mirror to Serial as a fallback
    Serial.print(elapsed, 1); Serial.print(",");
    Serial.print(temp,    1); Serial.print(",");
    Serial.println(hum,   1);
  }
}
