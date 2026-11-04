// The tests of this layer were written when the interface was Vietnamese only, and they read Vietnamese sentences. The language of a
// browser is the default of the interface (U-007a Q2), so the test browser is a Vietnamese one; the tests of the language itself
// (src/tests/ui_language.test.tsx) change it on purpose.
Object.defineProperty(window.navigator, 'language', { value: 'vi-VN', configurable: true })
