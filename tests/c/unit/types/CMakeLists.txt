# uuid.h is header-only, so this unit target has no production .c. The source
# manifest still matches every handwritten runtime .c one-to-one.
btsig_add_header_unit_test(btsig_types_uuid_unit uuid_test.c)
