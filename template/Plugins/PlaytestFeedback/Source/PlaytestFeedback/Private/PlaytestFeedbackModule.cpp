#include "Modules/ModuleManager.h"

// The runtime work happens in UPlaytestFeedbackSubsystem (one per game instance); the module itself needs no startup code.
IMPLEMENT_MODULE(FDefaultModuleImpl, PlaytestFeedback)
