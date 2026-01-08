#!/usr/bin/env node

import fs from 'fs';
import path from 'path';
import pdfParse from 'pdf-parse';
import { translate } from '@vitalets/google-translate-api';
import { program } from 'commander';

const LANGUAGES = {
    auto: 'Detect language',
    af: 'Afrikaans',
    sq: 'Albanian',
    ar: 'Arabic',
    hy: 'Armenian',
    az: 'Azerbaijani',
    eu: 'Basque',
    be: 'Belarusian',
    bn: 'Bengali',
    bg: 'Bulgarian',
    ca: 'Catalan',
    'zh-CN': 'Chinese (simplified)',
    'zh-TW': 'Chinese (traditional)',
    hr: 'Croatian',
    cs: 'Czech',
    da: 'Danish',
    nl: 'Dutch',
    en: 'English',
    et: 'Estonian',
    tl: 'Filipino',
    fi: 'Finnish',
    fr: 'French',
    gl: 'Galician',
    ka: 'Georgian',
    de: 'German',
    el: 'Greek',
    ht: 'Haitian Creole',
    iw: 'Hebrew',
    hi: 'Hindi',
    hu: 'Hungarian',
    is: 'Icelandic',
    id: 'Indonesian',
    ga: 'Irish',
    it: 'Italian',
    ja: 'Japanese',
    ko: 'Korean',
    lv: 'Latvian',
    lt: 'Lithuanian',
    mk: 'Macedonian',
    ms: 'Malay',
    mt: 'Maltese',
    no: 'Norwegian',
    fa: 'Persian',
    pl: 'Polish',
    pt: 'Portuguese',
    ro: 'Romanian',
    ru: 'Russian',
    sr: 'Serbian',
    sk: 'Slovak',
    sl: 'Slovenian',
    es: 'Spanish',
    sw: 'Swahili',
    sv: 'Swedish',
    th: 'Thai',
    tr: 'Turkish',
    uk: 'Ukrainian',
    ur: 'Urdu',
    vi: 'Vietnamese',
    cy: 'Welsh',
    yi: 'Yiddish'
};

/**
 * Extract text from PDF file
 */
async function extractTextFromPDF(filePath) {
    const dataBuffer = fs.readFileSync(filePath);
    const data = await pdfParse(dataBuffer);
    return data.text;
}

/**
 * Translate text in chunks to avoid API limits
 */
async function translateText(text, sourceLang = 'auto', targetLang = 'en') {
    const CHUNK_SIZE = 4500; // Google Translate has ~5000 char limit
    const chunks = [];

    // Split text into chunks
    for (let i = 0; i < text.length; i += CHUNK_SIZE) {
        chunks.push(text.substring(i, i + CHUNK_SIZE));
    }

    console.log(`Translating ${chunks.length} chunk(s)...`);

    const translatedChunks = [];

    for (let i = 0; i < chunks.length; i++) {
        try {
            console.log(`Processing chunk ${i + 1}/${chunks.length}...`);

            const result = await translate(chunks[i], {
                from: sourceLang,
                to: targetLang
            });

            translatedChunks.push(result.text);

            // Add delay to avoid rate limiting
            if (i < chunks.length - 1) {
                await new Promise(resolve => setTimeout(resolve, 1000));
            }
        } catch (error) {
            console.error(`Error translating chunk ${i + 1}:`, error.message);
            translatedChunks.push(`[Translation error for chunk ${i + 1}]`);
        }
    }

    return translatedChunks.join('');
}

/**
 * Main function
 */
async function main() {
    program
        .name('pdf-translator')
        .description('Translate PDF documents using Google Translate')
        .version('1.0.0')
        .argument('<pdf-file>', 'PDF file to translate')
        .option('-s, --source <lang>', 'Source language code (default: auto)', 'auto')
        .option('-t, --target <lang>', 'Target language code (default: en)', 'en')
        .option('-o, --output <file>', 'Output file (default: <input>_translated.txt)')
        .option('-l, --list-languages', 'List available language codes')
        .action(async (pdfFile, options) => {
            if (options.listLanguages) {
                console.log('\nAvailable languages:');
                Object.entries(LANGUAGES).forEach(([code, name]) => {
                    console.log(`  ${code.padEnd(8)} - ${name}`);
                });
                return;
            }

            // Check if file exists
            if (!fs.existsSync(pdfFile)) {
                console.error(`Error: File not found: ${pdfFile}`);
                process.exit(1);
            }

            // Validate language codes
            if (options.source !== 'auto' && !LANGUAGES[options.source]) {
                console.error(`Error: Invalid source language: ${options.source}`);
                console.log('Use --list-languages to see available codes');
                process.exit(1);
            }

            if (!LANGUAGES[options.target]) {
                console.error(`Error: Invalid target language: ${options.target}`);
                console.log('Use --list-languages to see available codes');
                process.exit(1);
            }

            try {
                console.log(`Extracting text from ${pdfFile}...`);
                const text = await extractTextFromPDF(pdfFile);

                console.log(`Extracted ${text.length} characters`);

                if (!text.trim()) {
                    console.error('Error: No text found in PDF');
                    process.exit(1);
                }

                console.log(`Translating from ${options.source} to ${options.target}...`);
                const translatedText = await translateText(text, options.source, options.target);

                // Determine output file
                const outputFile = options.output ||
                    path.join(
                        path.dirname(pdfFile),
                        path.basename(pdfFile, '.pdf') + '_translated.txt'
                    );

                // Write to file
                fs.writeFileSync(outputFile, translatedText, 'utf8');

                console.log(`\n✓ Translation complete!`);
                console.log(`Output saved to: ${outputFile}`);

            } catch (error) {
                console.error('Error:', error.message);
                process.exit(1);
            }
        });

    program.parse();
}

// Handle --list-languages flag
if (process.argv.includes('--list-languages') || process.argv.includes('-l')) {
    console.log('\nAvailable languages:');
    Object.entries(LANGUAGES).forEach(([code, name]) => {
        console.log(`  ${code.padEnd(8)} - ${name}`);
    });
    process.exit(0);
}

main();
