// Debounced push-button state. In a header so Arduino's auto-generated
// prototypes (placed at the top of the .ino) can see the type.
#pragma once
#include <Arduino.h>
struct Button { uint8_t pin; bool stable; bool lastRead; uint32_t changedAt; uint32_t pressedAt; bool longFired; };
