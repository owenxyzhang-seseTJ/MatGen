/**
 * MatGen — i18n Text Renderer
 *
 * Supports:
 * - Simple interpolation: t('key', { name: 'value' }) replaces {name} with 'value'
 * - HTML in translations: templates can contain HTML tags, which are preserved in output
 *
 * Usage:
 *   import { renderI18nText } from '@/i18n/renderer';
 *   const text = renderI18nText('Hello, {name}!', { name: 'World' });
 *   // => 'Hello, World!'
 */

/**
 * Render an i18n template string with parameter interpolation.
 *
 * Replaces all `{paramName}` placeholders in the template with the corresponding
 * values from `params`. HTML tags in the template are preserved.
 *
 * @param template - The template string with `{paramName}` placeholders
 * @param params - Optional record of parameter values to interpolate
 * @returns The rendered string with all placeholders replaced
 *
 * @example
 * renderI18nText('Hello, {name}!', { name: 'World' })
 * // => 'Hello, World!'
 *
 * @example
 * renderI18nText('<b>Bold</b> and {italic}', { italic: '<i>italic</i>' })
 * // => '<b>Bold</b> and <i>italic</i>'
 */
export function renderI18nText(template: string, params?: Record<string, string>): string {
  if (!params) return template;

  let result = template;

  // Replace {paramName} with the corresponding value from params
  // Uses a regex to find all {paramName} patterns and replace them
  result = result.replace(/\{([a-zA-Z_][a-zA-Z0-9_]*)\}/g, (match, paramName) => {
    return params[paramName] ?? match;
  });

  return result;
}
