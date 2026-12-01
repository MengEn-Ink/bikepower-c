#pragma once
#include <stdbool.h>

bool recovery_guard_begin(const char *operation);
void recovery_guard_end(void);
