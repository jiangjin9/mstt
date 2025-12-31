import eslint from '@eslint/js';
import tseslint from 'typescript-eslint';
import reactPlugin from 'eslint-plugin-react';
import reactHooksPlugin from 'eslint-plugin-react-hooks';
import globals from 'globals';
import { FlatCompat } from '@eslint/eslintrc';

const compat = new FlatCompat({
	baseDirectory: import.meta.dirname,
});

const typeCheckedConfig = tseslint.configs.recommendedTypeChecked
	.filter(c => c.rules)
	.reduce((acc, c) => ({ ...acc, ...c.rules }), {});

export default [
	{
		ignores: ['src-tauri/**', 'dist/**', 'node_modules/**', '.rsbuild/**'],
	},
	{
		languageOptions: {
			globals: {
				...globals.browser,
				...globals.es2021,
			},
		},
	},
	{
		files: ['**/*.{js,jsx,ts,tsx}'],
		settings: {
			react: {
				version: 'detect',
			},
		},
	},
	eslint.configs.recommended,
	...tseslint.configs.recommended,
	...compat.extends('plugin:react/recommended'),
	...compat.extends('plugin:react/jsx-runtime'),
	{
		files: ['**/*.ts', '**/*.tsx'],
		languageOptions: {
			parser: tseslint.parser,
			parserOptions: {
				ecmaFeatures: { jsx: true },
				sourceType: 'module',
				project: true,
				tsconfigRootDir: import.meta.dirname,
			},
		},
		plugins: {
			'@typescript-eslint': tseslint.plugin,
		},
		rules: {
			...typeCheckedConfig,
		},
	},
	{
		files: ['src/**/*.{js,jsx,ts,tsx}'],
		plugins: {
			react: reactPlugin,
			'react-hooks': reactHooksPlugin,
		},
		rules: {
			'no-console': ['warn', { allow: ['warn', 'error'] }],
			'no-unused-vars': 'off',
			'react/react-in-jsx-scope': 'off',
			'react/prop-types': 'off',
			'react-hooks/rules-of-hooks': 'error',
			'react-hooks/exhaustive-deps': 'off',
			'quotes': ['error', 'single', { avoidEscape: true, allowTemplateLiterals: true }],
			'semi': ['error', 'always'],
			'comma-dangle': ['error', 'only-multiline'],
			'curly': ['error', 'all'],
			'no-extra-semi': 'error',
			'@typescript-eslint/no-explicit-any': 'off',
			'@typescript-eslint/no-unsafe-member-access': 'off',
			'@typescript-eslint/no-unsafe-call': 'off',
			'@typescript-eslint/no-unsafe-assignment': 'off',
			'@typescript-eslint/no-unsafe-argument': 'off',
			'@typescript-eslint/no-unsafe-return': 'off',
			'@typescript-eslint/no-floating-promises': 'off',
			'no-multiple-empty-lines': ['error', { max: 1 }],
			'@typescript-eslint/no-misused-promises': 'off',
			'@typescript-eslint/no-unused-vars': [
				'error',
				{
					argsIgnorePattern: '^_',
					varsIgnorePattern: '^_',
					caughtErrorsIgnorePattern: '^_',
				}
			],
			'indent': ['error', 4, { SwitchCase: 1 }],
			'max-len': ['error', 200],
			'max-lines': ['error', 2000],
			'jsx-quotes': ['error', 'prefer-double'],
			'@typescript-eslint/explicit-function-return-type': 'error',
			'no-useless-return': 'error',
			'@typescript-eslint/no-redundant-type-constituents': 'off',
			'prefer-template': 'error',
			'eqeqeq': ['error', 'always'],
		},
	},
];