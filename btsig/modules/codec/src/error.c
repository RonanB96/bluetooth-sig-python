#include "internal.h"

btsig_error codec_make_error(btsig_status status, const char* field, btsig_bytes bytes) {
    btsig_error error = {0};
    error.status = status;
    error.field = field;
    error.bytes = bytes;
    return error;
}

btsig_error codec_annotate(btsig_error error, const char* field, btsig_bytes bytes) {
    error.characteristic = NULL;
    error.field = field;
    error.bytes = bytes;
    return error;
}

btsig_error codec_accept(btsig_bytes bytes) {
    return codec_make_error(BTSIG_OK, NULL, bytes);
}
