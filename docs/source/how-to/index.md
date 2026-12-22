# How-to Guides

| Task | Guide |
| --- | --- |
| Decode or encode a generated characteristic | [Characteristic values](characteristics.md) |
| Integrate the codec with an existing BLE stack | [BLE integration](ble-integration.md) |
| Parse and build Advertising Data | [Advertising Data](advertising-parsing.md) |
| Add support for an unsupported schema | [Adding characteristics](adding-characteristics.md) |
| Run the C and build-tool checks | [Testing](testing.md) |
| Contribute changes | [Repository contribution guide](https://github.com/RonanB96/bluetooth-sig-python/blob/main/CONTRIBUTING.md) |

Profiles, connection management and controller operation are not current library features.
Service membership checks use the generated helper. Characteristic UUID dispatch looks up
generated codecs.

```{toctree}
:maxdepth: 1
:hidden:

characteristics
ble-integration
advertising-parsing
adding-characteristics
testing
```
