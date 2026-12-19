/* 对照规范化与完整配置导入；均不含 HTTP、NVS 和无线链路。 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "config_store.h"
#include "json_miniparse.h"

static double bench(const char *input, unsigned loops, int full)
{
    char out[CONFIG_JSON_MAX_LEN];
    config_data_t config;
    clock_t start = clock();
    for (unsigned i = 0; i < loops; i++) {
        if (full ? !config_store_deserialize(input, &config) : !json_normalize_object(input, out, sizeof(out))) exit(2);
    }
    return (double)(clock() - start) * 1e6 / CLOCKS_PER_SEC / loops;
}

int main(void)
{
    const char *compact = "{\"schema_ver\":15,\"power\":200,\"bridge_devices\":[]}";
    char padded[CONFIG_JSON_MAX_LEN], pretty[CONFIG_JSON_MAX_LEN];
    config_data_t defaults;
    char normal[CONFIG_JSON_MAX_LEN];
    config_store_defaults(&defaults);
    if (!config_store_serialize(&defaults, normal, sizeof(normal))) return 1;
    size_t len = strlen(compact);
    memcpy(padded, compact, len);
    memset(padded + len, ' ', sizeof(padded) - len - 1);
    padded[sizeof(padded) - 1] = 0;
    snprintf(pretty, sizeof(pretty), "{\n    \"schema_ver\": 15,\n    \"power\": 200,\n    \"bridge_devices\": []\n}");
    struct {const char *label, *text; unsigned loops;} cases[] = {
        {"compact", compact, 500000}, {"pretty", pretty, 500000},
        {"default-export", normal, 5000}, {"capacity-padding", padded, 2000}
    };
    for (size_t j = 0; j < sizeof(cases) / sizeof(cases[0]); j++) {
        for (int full = 0; full <= 1; full++) {
            unsigned loops = full && cases[j].loops > 5000 ? 5000 : cases[j].loops;
            double unit = bench(cases[j].text, loops, full);
            while (unit * loops < 100000.0 && loops < 20000000u) {
                loops *= 2;
                unit = bench(cases[j].text, loops, full);
            }
            printf("%s/%s (%zu bytes; %u iterations), us/op:", full ? "import" : "normalize", cases[j].label, strlen(cases[j].text), loops);
            for (unsigned trial = 0; trial < 5; trial++)
                printf(" %.3f", bench(cases[j].text, loops, full));
            puts("");
        }
    }
    return 0;
}
