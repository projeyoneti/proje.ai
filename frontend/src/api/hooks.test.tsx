/**
 * @vitest-environment jsdom
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

import * as hooks from '../api/hooks';

vi.mock('../api/client', () => {
  const mockApi = {
    post: vi.fn(),
    get: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    defaults: { baseURL: '/api' },
    interceptors: {
      request: { use: vi.fn(), handlers: [{ fulfilled: (c: any) => c }] },
      response: { use: vi.fn(), handlers: { rejected: vi.fn() } },
    },
  };
  return { default: mockApi };
});

const createWrapper = () => {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  const Wrapper = ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={qc}>{children}</QueryClientProvider>
  );
  return { Wrapper, qc };
};

describe('API Hooks', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('useLogin calls correct endpoint', async () => {
    const client = await import('../api/client');
    (client.default.post as any).mockResolvedValue({
      data: { access_token: 'tok', user: { id: '1' } },
    });

    const { Wrapper } = createWrapper();
    const { result } = renderHook(() => hooks.useLogin(), { wrapper: Wrapper });

    const data = await result.current.mutateAsync({
      email: 'test@test.com',
      password: 'pass',
    });

    expect(client.default.post).toHaveBeenCalledWith('/auth/login', {
      email: 'test@test.com',
      password: 'pass',
    });
    expect(data.access_token).toBe('tok');
  });

  it('useProjects calls correct endpoint', async () => {
    const client = await import('../api/client');
    (client.default.get as any).mockResolvedValue({
      data: { projects: [{ id: '1', name: 'Test' }] },
    });

    const { Wrapper } = createWrapper();
    const { result } = renderHook(() => hooks.useProjects(), { wrapper: Wrapper });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(client.default.get).toHaveBeenCalledWith('/projects');
  });

  it('useDocument disabled when no docId', async () => {
    const client = await import('../api/client');
    const { Wrapper } = createWrapper();
    renderHook(() => hooks.useDocument(''), { wrapper: Wrapper });
    expect(client.default.get).not.toHaveBeenCalled();
  });

  it('useDocument calls endpoint when docId provided', async () => {
    const client = await import('../api/client');
    (client.default.get as any).mockResolvedValue({
      data: { id: 'doc1', file_name: 'test.pdf', fields: [] },
    });

    const { Wrapper } = createWrapper();
    renderHook(() => hooks.useDocument('doc1'), { wrapper: Wrapper });

    await waitFor(() => expect(client.default.get).toHaveBeenCalled());
    expect(client.default.get).toHaveBeenCalledWith('/documents/doc1');
  });
});
