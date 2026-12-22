#define _POSIX_C_SOURCE 200809L

#include "btsig/ad/ad_types.h"
#include "btsig/ad/advertising_interval.h"
#include "btsig/ad/appearance.h"
#include "btsig/ad/complete_list_of_128_bit_service_or_service_class_uuids.h"
#include "btsig/ad/complete_list_of_16_bit_service_or_service_class_uuids.h"
#include "btsig/ad/complete_list_of_32_bit_service_or_service_class_uuids.h"
#include "btsig/ad/complete_local_name.h"
#include "btsig/ad/flags.h"
#include "btsig/ad/incomplete_list_of_128_bit_service_or_service_class_uuids.h"
#include "btsig/ad/incomplete_list_of_16_bit_service_or_service_class_uuids.h"
#include "btsig/ad/incomplete_list_of_32_bit_service_or_service_class_uuids.h"
#include "btsig/ad/le_bluetooth_device_address.h"
#include "btsig/ad/le_role.h"
#include "btsig/ad/list_of_128_bit_service_solicitation_uuids.h"
#include "btsig/ad/list_of_16_bit_service_solicitation_uuids.h"
#include "btsig/ad/list_of_32_bit_service_solicitation_uuids.h"
#include "btsig/ad/manufacturer_specific_data.h"
#include "btsig/ad/peripheral_connection_interval_range.h"
#include "btsig/ad/service_data_128_bit_uuid.h"
#include "btsig/ad/service_data_16_bit_uuid.h"
#include "btsig/ad/service_data_32_bit_uuid.h"
#include "btsig/ad/shortened_local_name.h"
#include "btsig/ad/tx_power_level.h"
#include "btsig/advertising/advertising.h"
#include "btsig/advertising/parsed.h"
#include "btsig/assigned_numbers/assigned_numbers.h"
#include "btsig/schema/descriptor.h"
#include "btsig/service_data/service_data.h"

#include <bluetooth/bluetooth.h>
#include <bluetooth/hci.h>
#include <bluetooth/hci_lib.h>
#include <errno.h>
#include <inttypes.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum {
    DEFAULT_SCAN_SECONDS = 10,
    MAX_SCAN_SECONDS = 300,
    HCI_EVENT_OFFSET = 3,
    LE_REPORT_DATA_LENGTH_OFFSET = 8,
    POLL_TIMEOUT_MS = 250,
    DECODED_ENTRY_CAPACITY = 128,
    DECODED_SCRATCH_CAPACITY = 4096,
};

static volatile sig_atomic_t stop_requested = 0;

typedef union decode_scratch {
    max_align_t alignment;
    uint8_t bytes[DECODED_SCRATCH_CAPACITY];
} decode_scratch;

static void request_stop(int signal_number) {
    (void)signal_number;
    stop_requested = 1;
}

static const char* status_name(btsig_status status) {
    switch (status) {
    case BTSIG_OK:
        return "BTSIG_OK";
    case BTSIG_INSUFFICIENT_DATA:
        return "BTSIG_INSUFFICIENT_DATA";
    case BTSIG_LENGTH_MISMATCH:
        return "BTSIG_LENGTH_MISMATCH";
    case BTSIG_UNKNOWN_UUID:
        return "BTSIG_UNKNOWN_UUID";
    case BTSIG_OUT_OF_RANGE:
        return "BTSIG_OUT_OF_RANGE";
    case BTSIG_BUFFER_TOO_SMALL:
        return "BTSIG_BUFFER_TOO_SMALL";
    case BTSIG_INVALID_ARGUMENT:
        return "BTSIG_INVALID_ARGUMENT";
    case BTSIG_NOT_KNOWN:
        return "BTSIG_NOT_KNOWN";
    case BTSIG_NOT_VALID:
        return "BTSIG_NOT_VALID";
    case BTSIG_NOT_CONFIGURED:
        return "BTSIG_NOT_CONFIGURED";
    case BTSIG_UNKNOWN_AD_TYPE:
        return "BTSIG_UNKNOWN_AD_TYPE";
    case BTSIG_OR_GREATER:
        return "BTSIG_OR_GREATER";
    case BTSIG_NOT_AVAILABLE:
        return "BTSIG_NOT_AVAILABLE";
    }
    return "BTSIG_STATUS";
}

static void print_hex(const uint8_t* data, size_t size) {
    size_t index = 0;
    for (index = 0; index < size; ++index) {
        printf("%s%02X", index == 0 ? "" : " ", data[index]);
    }
}

static void print_uuid16_list(const btsig_uuid16* values, size_t count) {
    printf("UUIDs =");
    for (size_t index = 0; index < count; ++index) {
        const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = values[index]}};
        const char* name = btsig_service_uuid_name(&uuid);
        printf("%s0x%04" PRIX16, index == 0 ? " " : ", ", values[index]);
        if (name != NULL) {
            printf(" (%s)", name);
        }
    }
}

static void print_uuid32_list(const btsig_uuid32* values, size_t count) {
    printf("UUIDs =");
    for (size_t index = 0; index < count; ++index) {
        const btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_32, .as = {.u32 = values[index]}};
        const char* name = btsig_service_uuid_name(&uuid);
        printf("%s0x%08" PRIX32, index == 0 ? " " : ", ", values[index]);
        if (name != NULL) {
            printf(" (%s)", name);
        }
    }
}

static void print_uuid128_list(const btsig_uuid128* values, size_t count) {
    printf("UUIDs =");
    for (size_t index = 0; index < count; ++index) {
        btsig_uuid uuid = {.kind = BTSIG_UUID_KIND_128};
        memcpy(uuid.as.u128, values[index], BTSIG_UUID128_OCTETS);
        const char* name = btsig_service_uuid_name(&uuid);
        printf("%s", index == 0 ? " " : ", ");
        print_hex(values[index], BTSIG_UUID128_OCTETS);
        if (name != NULL) {
            printf(" (%s)", name);
        }
    }
}

static void print_opaque_service_data(const uint8_t* data, size_t size) {
    printf(", data =");
    if (size != 0) {
        printf(" ");
        print_hex(data, size);
    }
}

static const char* remainder_field_name(const btsig_schema_descriptor* descriptor, const btsig_field_row* row) {
    if (descriptor->tables.text == NULL || row->name_offset == BTSIG_NO_TEXT) {
        return "field";
    }
    return descriptor->tables.text + row->name_offset;
}

static void print_remainder_field_label(const char* name) {
    bool word_start = true;
    size_t index = 0;
    for (index = 0; name[index] != '\0'; ++index) {
        char glyph = name[index];
        if (glyph == '_') {
            putchar(' ');
            word_start = true;
            continue;
        }
        if (word_start && glyph >= 'a' && glyph <= 'z') {
            glyph = (char)(glyph - 'a' + 'A');
        }
        putchar(glyph);
        word_start = false;
    }
}

static void print_remainder_integer(btsig_value_kind kind, const uint8_t* address) {
    switch (kind) {
    case BTSIG_VALUE_UINT8: {
        uint8_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        printf("0x%02" PRIX8, stored);
        return;
    }
    case BTSIG_VALUE_UINT16: {
        uint16_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        printf("0x%04" PRIX16, stored);
        return;
    }
    case BTSIG_VALUE_UINT32: {
        uint32_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        printf("0x%08" PRIX32, stored);
        return;
    }
    case BTSIG_VALUE_UINT64: {
        uint64_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        printf("0x%016" PRIX64, stored);
        return;
    }
    case BTSIG_VALUE_SINT8: {
        int8_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        printf("%" PRId8, stored);
        return;
    }
    case BTSIG_VALUE_SINT16: {
        int16_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        printf("%" PRId16, stored);
        return;
    }
    case BTSIG_VALUE_SINT32: {
        int32_t stored = 0;
        memcpy(&stored, address, sizeof stored);
        printf("%" PRId32, stored);
        return;
    }
    case BTSIG_VALUE_DOUBLE: {
        double stored = 0;
        memcpy(&stored, address, sizeof stored);
        printf("%g", stored);
        return;
    }
    case BTSIG_VALUE_UTF8:
    case BTSIG_VALUE_UUID:
    case BTSIG_VALUE_UINT128:
    case BTSIG_VALUE_SCALAR:
        break;
    }
    printf("?");
}

static void print_remainder_members(const btsig_schema_descriptor* descriptor, const uint8_t* value) {
    size_t index = 0;
    if (descriptor->tables.fields == NULL) {
        return;
    }
    for (index = 0; index < descriptor->layout.field_count; ++index) {
        const btsig_field_row* row = &descriptor->tables.fields[index];
        printf(", ");
        print_remainder_field_label(remainder_field_name(descriptor, row));
        printf(" = ");
        print_remainder_integer((btsig_value_kind)row->member_kind, value + row->member_offset);
    }
}

static void print_mapped_service_data(const btsig_uuid* uuid, const uint8_t* remainder, size_t remainder_size) {
    const btsig_schema_descriptor* descriptor = NULL;
    decode_scratch decoded = {0};
    btsig_error lookup = btsig_service_data_remainder_descriptor(uuid, &descriptor);
    btsig_error error = {0};
    if (lookup.status == BTSIG_UNKNOWN_UUID) {
        print_opaque_service_data(remainder, remainder_size);
        return;
    }
    if (lookup.status != BTSIG_OK) {
        printf(", remainder -> %s", status_name(lookup.status));
        return;
    }
    if (descriptor == NULL || descriptor->layout.size > sizeof decoded.bytes) {
        printf(", remainder -> %s", status_name(BTSIG_BUFFER_TOO_SMALL));
        return;
    }
    error = btsig_decode_service_data_remainder(uuid, (btsig_bytes){remainder, remainder_size}, NULL, decoded.bytes,
                                                descriptor->layout.size);
    if (error.status != BTSIG_OK) {
        printf(", remainder -> %s", status_name(error.status));
        return;
    }
    print_remainder_members(descriptor, decoded.bytes);
}

static void print_service_data16(btsig_uuid16 uuid, const uint8_t* data, size_t size) {
    const btsig_uuid assigned = {.kind = BTSIG_UUID_KIND_16, .as = {.u16 = uuid}};
    const char* name = btsig_service_uuid_name(&assigned);
    printf("service UUID = 0x%04" PRIX16, uuid);
    if (name != NULL) {
        printf(" (%s)", name);
    }
    print_mapped_service_data(&assigned, data, size);
}

static void print_service_data32(btsig_uuid32 uuid, const uint8_t* data, size_t size) {
    const btsig_uuid assigned = {.kind = BTSIG_UUID_KIND_32, .as = {.u32 = uuid}};
    const char* name = btsig_service_uuid_name(&assigned);
    printf("service UUID = 0x%08" PRIX32, uuid);
    if (name != NULL) {
        printf(" (%s)", name);
    }
    print_mapped_service_data(&assigned, data, size);
}

static void print_service_data128(const btsig_uuid128 uuid, const uint8_t* data, size_t size) {
    btsig_uuid assigned = {.kind = BTSIG_UUID_KIND_128};
    memcpy(assigned.as.u128, uuid, BTSIG_UUID128_OCTETS);
    const char* name = btsig_service_uuid_name(&assigned);
    printf("service UUID = ");
    print_hex(uuid, BTSIG_UUID128_OCTETS);
    if (name != NULL) {
        printf(" (%s)", name);
    }
    print_mapped_service_data(&assigned, data, size);
}

static void print_decoded_value(const btsig_ad_decoded_entry* entry) {
    switch (entry->type) {
    case BTSIG_AD_TYPE_FLAGS: {
        const btsig_flags* value = entry->value;
        printf("flags =");
        for (size_t index = 0; index < value->flags.count; ++index) {
            printf("%s0x%02X", index == 0 ? " " : ", ", value->flags.data[index]);
        }
        break;
    }
    case BTSIG_AD_TYPE_SHORTENED_LOCAL_NAME: {
        const btsig_shortened_local_name* value = entry->value;
        printf("shortened local name = %.*s", (int)value->shortened_local_name.size,
               (const char*)value->shortened_local_name.data);
        break;
    }
    case BTSIG_AD_TYPE_COMPLETE_LOCAL_NAME: {
        const btsig_complete_local_name* value = entry->value;
        printf("complete local name = %.*s", (int)value->complete_local_name.size,
               (const char*)value->complete_local_name.data);
        break;
    }
    case BTSIG_AD_TYPE_INCOMPLETE_LIST_OF_16_BIT_SERVICE_OR_SERVICE_CLASS_UUIDS:
        print_uuid16_list(((const btsig_incomplete_list_of_16_bit_service_or_service_class_uuids*)entry->value)
                              ->service_or_service_class_uuids.data,
                          ((const btsig_incomplete_list_of_16_bit_service_or_service_class_uuids*)entry->value)
                              ->service_or_service_class_uuids.count);
        break;
    case BTSIG_AD_TYPE_COMPLETE_LIST_OF_16_BIT_SERVICE_OR_SERVICE_CLASS_UUIDS:
        print_uuid16_list(((const btsig_complete_list_of_16_bit_service_or_service_class_uuids*)entry->value)
                              ->service_or_service_class_uuids.data,
                          ((const btsig_complete_list_of_16_bit_service_or_service_class_uuids*)entry->value)
                              ->service_or_service_class_uuids.count);
        break;
    case BTSIG_AD_TYPE_INCOMPLETE_LIST_OF_32_BIT_SERVICE_OR_SERVICE_CLASS_UUIDS:
        print_uuid32_list(((const btsig_incomplete_list_of_32_bit_service_or_service_class_uuids*)entry->value)
                              ->service_or_service_class_uuids.data,
                          ((const btsig_incomplete_list_of_32_bit_service_or_service_class_uuids*)entry->value)
                              ->service_or_service_class_uuids.count);
        break;
    case BTSIG_AD_TYPE_COMPLETE_LIST_OF_32_BIT_SERVICE_OR_SERVICE_CLASS_UUIDS:
        print_uuid32_list(((const btsig_complete_list_of_32_bit_service_or_service_class_uuids*)entry->value)
                              ->service_or_service_class_uuids.data,
                          ((const btsig_complete_list_of_32_bit_service_or_service_class_uuids*)entry->value)
                              ->service_or_service_class_uuids.count);
        break;
    case BTSIG_AD_TYPE_INCOMPLETE_LIST_OF_128_BIT_SERVICE_OR_SERVICE_CLASS_UUIDS:
        print_uuid128_list(((const btsig_incomplete_list_of_128_bit_service_or_service_class_uuids*)entry->value)
                               ->service_or_service_class_uuids.data,
                           ((const btsig_incomplete_list_of_128_bit_service_or_service_class_uuids*)entry->value)
                               ->service_or_service_class_uuids.count);
        break;
    case BTSIG_AD_TYPE_COMPLETE_LIST_OF_128_BIT_SERVICE_OR_SERVICE_CLASS_UUIDS:
        print_uuid128_list(((const btsig_complete_list_of_128_bit_service_or_service_class_uuids*)entry->value)
                               ->service_or_service_class_uuids.data,
                           ((const btsig_complete_list_of_128_bit_service_or_service_class_uuids*)entry->value)
                               ->service_or_service_class_uuids.count);
        break;
    case BTSIG_AD_TYPE_TX_POWER_LEVEL:
        printf("tx power = %d dBm", (int)((const btsig_tx_power_level*)entry->value)->tx_power_level);
        break;
    case BTSIG_AD_TYPE_PERIPHERAL_CONNECTION_INTERVAL_RANGE:
        printf("connection interval = %.3f..%.3f ms",
               ((const btsig_peripheral_connection_interval_range*)entry->value)->connection_interval_minimum,
               ((const btsig_peripheral_connection_interval_range*)entry->value)->connection_interval_maximum);
        break;
    case BTSIG_AD_TYPE_LIST_OF_16_BIT_SERVICE_SOLICITATION_UUIDS:
        print_uuid16_list(
            ((const btsig_list_of_16_bit_service_solicitation_uuids*)entry->value)->service_solicitation_uuids.data,
            ((const btsig_list_of_16_bit_service_solicitation_uuids*)entry->value)->service_solicitation_uuids.count);
        break;
    case BTSIG_AD_TYPE_LIST_OF_128_BIT_SERVICE_SOLICITATION_UUIDS:
        print_uuid128_list(
            ((const btsig_list_of_128_bit_service_solicitation_uuids*)entry->value)->service_solicitation_uuids.data,
            ((const btsig_list_of_128_bit_service_solicitation_uuids*)entry->value)->service_solicitation_uuids.count);
        break;
    case BTSIG_AD_TYPE_SERVICE_DATA_16_BIT_UUID:
        print_service_data16(((const btsig_service_data_16_bit_uuid*)entry->value)->service_uuid,
                             ((const btsig_service_data_16_bit_uuid*)entry->value)->additional_service_data.data,
                             ((const btsig_service_data_16_bit_uuid*)entry->value)->additional_service_data.count);
        break;
    case BTSIG_AD_TYPE_APPEARANCE: {
        const uint16_t appearance = ((const btsig_appearance*)entry->value)->appearance;
        const char* name = btsig_appearance_name(appearance);
        printf("appearance = 0x%04" PRIX16, appearance);
        if (name != NULL) {
            printf(" (%s)", name);
        }
        break;
    }
    case BTSIG_AD_TYPE_ADVERTISING_INTERVAL:
        printf("advertising interval = %.3f ms",
               ((const btsig_advertising_interval*)entry->value)->advertising_interval);
        break;
    case BTSIG_AD_TYPE_LE_BLUETOOTH_DEVICE_ADDRESS:
        printf("LE address = 0x%012" PRIX64 ", type = %d",
               ((const btsig_le_bluetooth_device_address*)entry->value)->device_address,
               (int)((const btsig_le_bluetooth_device_address*)entry->value)->address_type);
        break;
    case BTSIG_AD_TYPE_LE_ROLE:
        printf("LE role = %d", (int)((const btsig_le_role*)entry->value)->le_role);
        break;
    case BTSIG_AD_TYPE_LIST_OF_32_BIT_SERVICE_SOLICITATION_UUIDS:
        print_uuid32_list(
            ((const btsig_list_of_32_bit_service_solicitation_uuids*)entry->value)->service_solicitation_uuids.data,
            ((const btsig_list_of_32_bit_service_solicitation_uuids*)entry->value)->service_solicitation_uuids.count);
        break;
    case BTSIG_AD_TYPE_SERVICE_DATA_32_BIT_UUID:
        print_service_data32(((const btsig_service_data_32_bit_uuid*)entry->value)->service_uuid,
                             ((const btsig_service_data_32_bit_uuid*)entry->value)->additional_service_data.data,
                             ((const btsig_service_data_32_bit_uuid*)entry->value)->additional_service_data.count);
        break;
    case BTSIG_AD_TYPE_SERVICE_DATA_128_BIT_UUID:
        print_service_data128(((const btsig_service_data_128_bit_uuid*)entry->value)->service_uuid,
                              ((const btsig_service_data_128_bit_uuid*)entry->value)->additional_service_data.data,
                              ((const btsig_service_data_128_bit_uuid*)entry->value)->additional_service_data.count);
        break;
    case BTSIG_AD_TYPE_MANUFACTURER_SPECIFIC_DATA: {
        const btsig_manufacturer_specific_data* value = entry->value;
        const char* name = btsig_company_name(value->company_identifier_code);
        printf("company = 0x%04" PRIX16, value->company_identifier_code);
        if (name != NULL) {
            printf(" (%s)", name);
        }
        printf(", manufacturer data =");
        if (value->manufacturer_specific_data.count != 0) {
            printf(" ");
            print_hex(value->manufacturer_specific_data.data, value->manufacturer_specific_data.count);
        }
        break;
    }
    default:
        printf("decoded fields = %u", (unsigned)entry->descriptor->layout.field_count);
        break;
    }
}

static int decode_payload(const uint8_t* payload, size_t payload_size) {
    btsig_ad_decoded_entry entries[DECODED_ENTRY_CAPACITY] = {0};
    decode_scratch scratch = {0};
    size_t entry_count = 0;
    btsig_error error =
        btsig_ad_parse_payload((btsig_bytes){payload, payload_size}, NULL, entries, DECODED_ENTRY_CAPACITY,
                               scratch.bytes, sizeof scratch.bytes, &entry_count);
    size_t matches = 0;
    if (error.status != BTSIG_OK) {
        printf("  advertising parse -> %s\n", status_name(error.status));
        return -1;
    }

    for (size_t index = 0; index < entry_count; ++index) {
        const btsig_ad_decoded_entry* entry = &entries[index];
        printf("  AD 0x%02X [", entry->type);
        print_hex(entry->raw.data, entry->raw.size);
        printf("]");

        if (entry->descriptor == NULL) {
            printf(" -> unsupported by generated AD schemas\n");
            continue;
        }
        if (entry->error.status != BTSIG_OK) {
            const char* field = entry->error.field == NULL ? "-" : entry->error.field;
            printf(" -> %s (field %s)\n", status_name(entry->error.status), field);
            continue;
        }

        printf(" -> %s: ", entry->descriptor->tables.text + entry->descriptor->identity.name_offset);
        print_decoded_value(entry);
        printf("\n");
        ++matches;
    }
    return (int)matches;
}

static int report_advertising(const uint8_t* meta_data, size_t meta_size) {
    size_t offset = 1;
    uint8_t report_count;
    uint8_t report_index;
    if (meta_size == 0) {
        return -1;
    }

    report_count = meta_data[0];
    for (report_index = 0; report_index < report_count; ++report_index) {
        char address[18];
        bdaddr_t raw_address;
        uint8_t data_size;
        int8_t rssi;
        if (offset + LE_ADVERTISING_INFO_SIZE > meta_size) {
            return -1;
        }
        data_size = meta_data[offset + LE_REPORT_DATA_LENGTH_OFFSET];
        if (offset + LE_ADVERTISING_INFO_SIZE + (size_t)data_size + 1 > meta_size) {
            return -1;
        }

        memcpy(&raw_address, meta_data + offset + 2, sizeof(raw_address));
        ba2str(&raw_address, address);
        rssi = (int8_t)meta_data[offset + LE_ADVERTISING_INFO_SIZE + data_size];
        printf("\n%s  event=0x%02X  RSSI=%d dBm\n", address, meta_data[offset], (int)rssi);
        (void)decode_payload(meta_data + offset + LE_ADVERTISING_INFO_SIZE, data_size);
        offset += LE_ADVERTISING_INFO_SIZE + (size_t)data_size + 1;
    }
    return 0;
}

static int process_event(const uint8_t* packet, size_t packet_size) {
    const hci_event_hdr* event;
    const evt_le_meta_event* meta;
    if (packet_size < HCI_EVENT_OFFSET + sizeof(*meta) || packet[0] != HCI_EVENT_PKT) {
        return 0;
    }
    event = (const hci_event_hdr*)(const void*)(packet + 1);
    if (event->evt != EVT_LE_META_EVENT || event->plen < sizeof(*meta) ||
        packet_size < (size_t)HCI_EVENT_OFFSET + event->plen) {
        return 0;
    }

    meta = (const evt_le_meta_event*)(const void*)(packet + HCI_EVENT_OFFSET);
    if (meta->subevent != EVT_LE_ADVERTISING_REPORT) {
        return 0;
    }
    if (report_advertising(meta->data, (size_t)event->plen - EVT_LE_META_EVENT_SIZE) != 0) {
        fprintf(stderr, "Ignored malformed LE advertising report\n");
    }
    return 1;
}

static int parse_seconds(const char* text, int* seconds) {
    char* end = NULL;
    long value;
    errno = 0;
    value = strtol(text, &end, 10);
    if (errno != 0 || end == text || *end != '\0' || value < 1 || value > MAX_SCAN_SECONDS) {
        return -1;
    }
    *seconds = (int)value;
    return 0;
}

static int parse_hex_nibble(char digit) {
    if (digit >= '0' && digit <= '9') {
        return digit - '0';
    }
    if (digit >= 'A' && digit <= 'F') {
        return digit - 'A' + 10;
    }
    if (digit >= 'a' && digit <= 'f') {
        return digit - 'a' + 10;
    }
    return -1;
}

static int parse_hex_byte(char high, char low, uint8_t* value) {
    int high_value = parse_hex_nibble(high);
    int low_value = parse_hex_nibble(low);
    if (high_value < 0 || low_value < 0) {
        return -1;
    }
    *value = (uint8_t)((high_value << 4) | low_value);
    return 0;
}

static int run_payload(const char* hex) {
    uint8_t payload[256];
    size_t size = strlen(hex);
    size_t index;
    if (size == 0 || size % 2 != 0 || size / 2 > sizeof(payload)) {
        fprintf(stderr, "Payload must contain 1..%zu complete hexadecimal octets\n", sizeof(payload));
        return 2;
    }
    for (index = 0; index < size / 2; ++index) {
        if (parse_hex_byte(hex[index * 2], hex[index * 2 + 1], &payload[index]) != 0) {
            fprintf(stderr, "Payload contains a non-hexadecimal character\n");
            return 2;
        }
    }
    return decode_payload(payload, size / 2) < 0 ? 1 : 0;
}

static int scan_advertising(int seconds) {
    struct hci_filter filter;
    struct pollfd descriptor;
    struct timespec started = {0};
    struct timespec now = {0};
    int device_id = hci_get_route(NULL);
    int socket = -1;
    int result = 1;
    bool scan_enabled = false;
    uint8_t packet[HCI_MAX_EVENT_SIZE] = {0};

    if (device_id < 0) {
        fprintf(stderr, "No Bluetooth controller found: %s\n", strerror(errno));
        return 1;
    }
    socket = hci_open_dev(device_id);
    if (socket < 0) {
        fprintf(stderr, "Cannot open hci%d: %s\n", device_id, strerror(errno));
        return 1;
    }

    hci_filter_clear(&filter);
    hci_filter_set_ptype(HCI_EVENT_PKT, &filter);
    hci_filter_set_event(EVT_LE_META_EVENT, &filter);
    if (setsockopt(socket, SOL_HCI, HCI_FILTER, &filter, sizeof(filter)) < 0) {
        fprintf(stderr, "Cannot configure HCI event filter: %s\n", strerror(errno));
        goto cleanup;
    }
    if (hci_le_set_scan_parameters(socket, 0x00, htobs(0x0010), htobs(0x0010), LE_PUBLIC_ADDRESS, 0x00, 1000) < 0) {
        fprintf(stderr, "Cannot configure LE scan (try CAP_NET_ADMIN): %s\n", strerror(errno));
        goto cleanup;
    }
    if (hci_le_set_scan_enable(socket, 0x01, 0x00, 1000) < 0) {
        fprintf(stderr, "Cannot enable LE scan (try CAP_NET_ADMIN): %s\n", strerror(errno));
        goto cleanup;
    }
    scan_enabled = true;

    if (clock_gettime(CLOCK_MONOTONIC, &started) != 0) {
        fprintf(stderr, "Cannot read monotonic clock: %s\n", strerror(errno));
        goto cleanup;
    }
    printf("Scanning for LE advertisements on hci%d for %d seconds; press Ctrl-C to stop.\n", device_id, seconds);

    descriptor.fd = socket;
    descriptor.events = POLLIN;
    for (;;) {
        ssize_t received;
        int ready = poll(&descriptor, 1, POLL_TIMEOUT_MS);
        if (ready < 0) {
            if (errno == EINTR) {
                if (stop_requested) {
                    break;
                }
                continue;
            }
            fprintf(stderr, "Waiting for HCI event failed: %s\n", strerror(errno));
            goto cleanup;
        }
        if (clock_gettime(CLOCK_MONOTONIC, &now) != 0) {
            fprintf(stderr, "Cannot read monotonic clock: %s\n", strerror(errno));
            goto cleanup;
        }
        if (stop_requested || now.tv_sec - started.tv_sec > seconds ||
            (now.tv_sec - started.tv_sec == seconds && now.tv_nsec >= started.tv_nsec)) {
            break;
        }
        if (ready == 0) {
            continue;
        }
        received = read(socket, packet, sizeof(packet));
        if (received < 0) {
            if (errno == EINTR) {
                continue;
            }
            fprintf(stderr, "Reading HCI event failed: %s\n", strerror(errno));
            goto cleanup;
        }
        (void)process_event(packet, (size_t)received);
    }
    result = 0;

cleanup:
    if (scan_enabled) {
        (void)hci_le_set_scan_enable(socket, 0x00, 0x00, 1000);
    }
    close(socket);
    return result;
}

static void print_usage(const char* program) {
    printf("Usage: %s [SECONDS]\n", program);
    printf("       %s --payload HEX\n", program);
    printf("\nSECONDS is 1..%d (default %d). HEX is the significant AD payload bytes.\n", MAX_SCAN_SECONDS,
           DEFAULT_SCAN_SECONDS);
}

int main(int argc, char** argv) {
    struct sigaction action = {0};
    int seconds = DEFAULT_SCAN_SECONDS;

    setvbuf(stdout, NULL, _IOLBF, 0);
    if (argc == 2 && strcmp(argv[1], "--help") == 0) {
        print_usage(argv[0]);
        return 0;
    }
    if (argc == 3 && strcmp(argv[1], "--payload") == 0) {
        return run_payload(argv[2]);
    }
    if (argc == 2 && parse_seconds(argv[1], &seconds) != 0) {
        fprintf(stderr, "Invalid duration '%s'; expected 1..%d\n", argv[1], MAX_SCAN_SECONDS);
        print_usage(argv[0]);
        return 2;
    }
    if (argc > 2) {
        print_usage(argv[0]);
        return 2;
    }

    action.sa_handler = request_stop;
    sigemptyset(&action.sa_mask);
    if (sigaction(SIGINT, &action, NULL) != 0 || sigaction(SIGTERM, &action, NULL) != 0) {
        fprintf(stderr, "Cannot install signal handler: %s\n", strerror(errno));
        return 1;
    }
    return scan_advertising(seconds);
}
