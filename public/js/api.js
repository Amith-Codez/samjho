// @ts-check
/** JSON calls to the Samjho API with one error shape. */

export class ApiError extends Error {}

/**
 * @param {Response} res
 * @returns {Promise<any>}
 */
async function parse(res) {
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(body?.error?.message ?? 'Something went wrong. Please try again.');
  return body;
}

/**
 * @param {string} path
 * @returns {Promise<any>}
 */
export async function getJSON(path) {
  return parse(await fetch(path, { headers: { accept: 'application/json' } }));
}

/**
 * @param {string} path
 * @param {unknown} body
 * @returns {Promise<any>}
 */
export async function postJSON(path, body) {
  try {
    const res = await fetch(path, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
    return await parse(res);
  } catch (err) {
    if (err instanceof ApiError) throw err;
    throw new ApiError('We could not reach Samjho. Check your connection and try again.');
  }
}
