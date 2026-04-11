/**
 * @vitest-environment jsdom
 */
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { BrowserRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Login from './Login';

// Mock hooks
vi.mock('../api/hooks', () => ({
  useLogin: () => ({
    mutateAsync: vi.fn().mockResolvedValue({
      access_token: 'fake-token',
      user: { id: '1', email: 'test@test.com', full_name: 'Test' },
    }),
    isPending: false,
  }),
  useRegister: () => ({
    mutateAsync: vi.fn().mockResolvedValue({
      access_token: 'fake-token',
      user: { id: '1', email: 'test@test.com', full_name: 'Test' },
    }),
    isPending: false,
  }),
}));

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
});

const renderLogin = () =>
  render(
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Login />
      </BrowserRouter>
    </QueryClientProvider>
  );

describe('Login', () => {
  it('renders login form', () => {
    renderLogin();
    expect(screen.getByPlaceholderText(/ornek@email.com/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/••••••••/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /giriş yap/i })).toBeInTheDocument();
  });

  it('shows register form when toggled', async () => {
    renderLogin();
    const toggleBtn = screen.getByText(/hesabım yok/i);
    toggleBtn.click();
    expect(screen.getByPlaceholderText(/adınız/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /kayıt ol/i })).toBeInTheDocument();
  });

  it('shows brand name', () => {
    renderLogin();
    expect(screen.getByText('DocuAgent')).toBeInTheDocument();
    expect(screen.getByText('Belge İşleme & Raporlama Sistemi')).toBeInTheDocument();
  });
});
