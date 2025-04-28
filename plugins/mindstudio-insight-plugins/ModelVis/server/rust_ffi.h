#pragma once

extern "C" {
    char *layout_rs(const char *path);

    char *subgraph_rs(const char *data);

    void free_string(char* s);
}
