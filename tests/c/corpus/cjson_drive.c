#include <stdio.h>
#include <stdlib.h>
#include "cJSON.h"
int main(void) {
    const char *text = "{\"city\":\"Kumasi\",\"people\":3630000,\"area\":254.0,\"tags\":[\"ashanti\",true,null,-6.7e1,\"t\\u00fcrk\\n\"],\"nested\":{\"a\":[1,2,[3,[4,{\"deep\":67}]]],\"e\":1e-7,\"big\":1.7976931348623157e308}}";
    cJSON *root = cJSON_Parse(text);
    if (!root) { printf("parse failed\n"); return 1; }
    cJSON_AddNumberToObject(root, "added", 67.25);
    cJSON_AddItemToObject(root, "list", cJSON_CreateIntArray((const int[]){5, 4, 3, 2, 1}, 5));
    cJSON_DeleteItemFromObject(root, "area");
    char *pretty = cJSON_Print(root);
    char *compact = cJSON_PrintUnformatted(root);
    cJSON *copy = cJSON_Duplicate(root, 1);
    printf("%s\n%s\n%d %d\n", pretty, compact, cJSON_Compare(root, copy, 1), cJSON_GetArraySize(cJSON_GetObjectItem(root, "tags")));
    printf("%s\n", cJSON_Parse("{\"a\": [1, 2,, ]}") ? "accepted" : "rejected");
    cJSON_Minify(pretty); printf("%s\n", pretty);
    free(pretty); free(compact); cJSON_Delete(copy); cJSON_Delete(root);
    return 0;
}
