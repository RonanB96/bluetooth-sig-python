#ifndef BTSIG_TEST_CODEC_FAKES_H
#define BTSIG_TEST_CODEC_FAKES_H

#include "btsig/types/status.h"

#include <stdbool.h>
#include <stddef.h>

void codec_fakes_reset(void);
void codec_fakes_set_measure_status(btsig_status status);
void codec_fakes_set_decode_status(btsig_status status);
void codec_fakes_set_encode_status(btsig_status status);
void codec_fakes_set_field_load(bool loaded);
void codec_fakes_set_queued_byte(uint8_t value);
size_t codec_fakes_measure_calls(void);
size_t codec_fakes_decode_calls(void);
size_t codec_fakes_encode_calls(void);
size_t codec_fakes_field_load_calls(void);
size_t codec_fakes_nonwriting_encodes(void);

#endif
