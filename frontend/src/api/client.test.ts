/**
 * @vitest-environment jsdom
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';

describe('API Client', () => {
  beforeEach(() => {
    vi.resetModules();
    localStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('sets baseURL to /api', async () => {
    const { default: api } = await import('../api/client');
    expect(api.defaults.baseURL).toBe('/api');
  });

  it('attaches Authorization header when token exists', async () => {
    localStorage.setItem('token', 'test-token-123');
    const { default: api } = await import('../api/client');
    const config = { headers: {} as Record<string, string> };
    const result = api.interceptors.request.handlers[0].fulfilled(config);
    expect(result.headers.Authorization).toBe('Bearer test-token-123');
  });

  it('does not attach Authorization header when no token', async () => {
    const { default: api } = await import('../api/client');
    const config = { headers: {} as Record<string, string> };
    const result = api.interceptors.request.handlers[0].fulfilled(config);
    expect(result.headers.Authorization).toBeUndefined();
  });

  it('clears token and redirects to login on 401', async () => {
    localStorage.setItem('token', 'test-token');
    localStorage.setItem('user', '{"id":"1"}');
    window.location.href = '/projects';

    const { default: api } = await import('../api/client');
    const error = { response: { status: 401 } };

    try {
      await api.interceptors.response.handlers.rejected(error);
    } catch {
      // expected
    }

    expect(localStorage.getItem('token')).toBeNull();
    expect(localStorage.getItem('user')).toBeNull();
    expect(window.location.href).toBe('http://localhost:3000/login');
  });
});
