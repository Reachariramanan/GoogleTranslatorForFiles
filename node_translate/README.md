# PDF Translator

A Node.js command-line tool to translate PDF documents using Google Translate API.

## Installation

```bash
npm install
```

## Usage

### Basic usage (translate to English):
```bash
node translate.js document.pdf
```

### Specify source and target languages:
```bash
node translate.js document.pdf --source fr --target en
```

### Specify custom output file:
```bash
node translate.js document.pdf --output translated.txt
```

### List available languages:
```bash
node translate.js --list-languages
```

## Options

- `-s, --source <lang>` - Source language code (default: auto-detect)
- `-t, --target <lang>` - Target language code (default: en)
- `-o, --output <file>` - Output file path (default: input_translated.txt)
- `-l, --list-languages` - Show all available language codes
- `-h, --help` - Show help
- `-V, --version` - Show version

## Examples

```bash
# Translate French PDF to English
node translate.js french-document.pdf --source fr --target en

# Translate to Spanish (auto-detect source)
node translate.js document.pdf --target es

# Custom output location
node translate.js document.pdf --output ./translations/result.txt
```

## Supported Languages

Run `node translate.js --list-languages` to see all supported language codes.

Common codes:
- `en` - English
- `es` - Spanish
- `fr` - French
- `de` - German
- `zh-CN` - Chinese (Simplified)
- `ja` - Japanese
- `ko` - Korean
- `ar` - Arabic
- `auto` - Auto-detect (source only)

## Notes

- The tool splits large PDFs into chunks to avoid API limits
- Translation may take time for large documents
- Output is saved as plain text file
- Rate limiting delays are added to prevent API errors

## License

GPL version 3 or any later version
