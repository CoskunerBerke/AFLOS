import React, { useState } from 'react';
import { KeyRound, UserPlus, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { DEMO_PASSWORD, SEEDED_USERS } from '../data/mockSeedData';
import { ROLE_LABELS } from '../utils/triage';
import { ROLE_HOME_TAB } from '../utils/rbac';
import type { ActiveTab, CurrentUser } from '../types/api';

interface LoginModalProps {
  open: boolean;
  onClose: () => void;
  onAuthenticated: (tab: ActiveTab) => void;
}

export const LoginModal: React.FC<LoginModalProps> = ({ open, onClose, onAuthenticated }) => {
  const { login, quickDemoLogin, registerCitizen } = useAuth();
  const [mode, setMode] = useState<'login' | 'register'>('login');

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const [fullName, setFullName] = useState('');
  const [tcKimlikNo, setTcKimlikNo] = useState('');
  const [phone, setPhone] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [regPassword, setRegPassword] = useState('');

  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!open) return null;

  const finishAuth = (authedUser: CurrentUser) => {
    onAuthenticated(ROLE_HOME_TAB[authedUser.role]);
    onClose();
  };

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const authed = await login(email, password);
      finishAuth(authed);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Giriş başarısız.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegisterSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const authed = await registerCitizen({
        full_name: fullName,
        tc_kimlik_no: tcKimlikNo,
        phone,
        email: regEmail,
        password: regPassword,
      });
      finishAuth(authed);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Kayıt oluşturulamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleQuickRole = async (targetEmail: string) => {
    setError(null);
    setSubmitting(true);
    try {
      const authed = await quickDemoLogin(targetEmail);
      finishAuth(authed);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Giriş başarısız.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <button
        type="button"
        aria-label="Pencereyi kapat"
        onClick={onClose}
        className="fixed inset-0 bg-[#0B0D12]/75 backdrop-blur-xs cursor-default"
      />
      <div className="relative z-10 bg-[#FAF9F6] rounded-xl shadow-2xl border border-[#DAD6CC] max-w-lg w-full overflow-hidden max-h-[92vh] overflow-y-auto">
        <div className="bg-[#111318] text-[#FAF9F6] px-6 py-4 flex items-center justify-between border-b border-white/10">
          <div>
            <div className="font-mono-code text-[10px] uppercase tracking-[0.18em] text-[#E53935]">
              Kimlik Doğrulama
            </div>
            <h2 className="font-bold text-base mt-0.5">AFLOS Hesap Girişi</h2>
            <p className="text-xs text-white/55">
              Sahte ihbarları önlemek için tüm işlemler doğrulanmış hesapla yapılır
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-white/10 text-white/60 hover:text-white cursor-pointer"
            aria-label="Kapat"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="grid grid-cols-2 border-b border-[#DAD6CC] bg-[#F2F0EA]">
          <button
            type="button"
            onClick={() => {
              setMode('login');
              setError(null);
            }}
            className={`py-3 font-mono-code text-xs font-semibold uppercase tracking-[0.12em] transition-colors cursor-pointer ${
              mode === 'login'
                ? 'bg-[#FAF9F6] text-[#111318] border-b-2 border-[#C81E1E]'
                : 'text-[#4B5162] hover:text-[#111318]'
            }`}
          >
            Giriş Yap
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('register');
              setError(null);
            }}
            className={`py-3 font-mono-code text-xs font-semibold uppercase tracking-[0.12em] transition-colors cursor-pointer ${
              mode === 'register'
                ? 'bg-[#FAF9F6] text-[#111318] border-b-2 border-[#C81E1E]'
                : 'text-[#4B5162] hover:text-[#111318]'
            }`}
          >
            Vatandaş Kaydı
          </button>
        </div>

        <div className="p-6 space-y-5">
          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-800 text-xs font-semibold">
              {error}
            </div>
          )}

          {mode === 'login' ? (
            <>
              <form onSubmit={handleLoginSubmit} className="space-y-4">
                <div>
                  <label
                    htmlFor="login-email"
                    className="block font-mono-code text-[11px] uppercase tracking-[0.12em] text-[#4B5162] mb-1.5"
                  >
                    E-Posta Adresi
                  </label>
                  <input
                    id="login-email"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-lg border border-[#DAD6CC] bg-white text-sm text-[#111318] focus:outline-none focus:border-[#111318]"
                    placeholder="ornek@aflos.org"
                  />
                </div>

                <div>
                  <label
                    htmlFor="login-password"
                    className="block font-mono-code text-[11px] uppercase tracking-[0.12em] text-[#4B5162] mb-1.5"
                  >
                    Parola
                  </label>
                  <input
                    id="login-password"
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-lg border border-[#DAD6CC] bg-white text-sm text-[#111318] focus:outline-none focus:border-[#111318]"
                    placeholder="••••••••"
                  />
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full min-h-[46px] inline-flex items-center justify-center gap-2 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] font-semibold text-sm transition-colors disabled:opacity-50 cursor-pointer"
                >
                  <KeyRound className="w-4 h-4" />
                  {submitting ? 'Doğrulanıyor...' : 'Giriş Yap'}
                </button>
              </form>

              <div className="pt-4 border-t border-[#E5E1D8] space-y-2.5">
                <div className="flex items-center justify-between">
                  <p className="font-mono-code text-[11px] font-semibold uppercase tracking-[0.12em] text-[#4B5162]">
                    Kayıtlı Test Hesapları
                  </p>
                  <span className="text-[11px] font-mono-code text-[#6E7485]">
                    Parola: {DEMO_PASSWORD}
                  </span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {SEEDED_USERS.map((u) => (
                    <button
                      key={u.id}
                      type="button"
                      disabled={submitting}
                      onClick={() => u.email && handleQuickRole(u.email)}
                      className="text-left p-2.5 rounded-lg bg-white border border-[#DAD6CC] hover:border-[#111318] transition-colors cursor-pointer"
                    >
                      <div className="text-xs font-bold text-[#111318]">{ROLE_LABELS[u.role]}</div>
                      <div className="text-[11px] font-medium text-[#4B5162]">{u.full_name}</div>
                      <div className="text-[10px] font-mono-code text-[#6E7485] truncate">
                        {u.email}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            </>
          ) : (
            <form onSubmit={handleRegisterSubmit} className="space-y-3.5">
              <p className="text-xs text-[#4B5162] leading-relaxed">
                Vatandaş hesabı oluşturarak kendi yardım taleplerinizi bildirebilir ve durumlarını
                takip edebilirsiniz. T.C. Kimlik Numarası doğrulaması cihaz üzerinde algoritmik
                olarak yapılır.
              </p>

              <div>
                <label
                  htmlFor="reg-full-name"
                  className="block font-mono-code text-[11px] uppercase tracking-[0.1em] text-[#4B5162] mb-1"
                >
                  Ad Soyad
                </label>
                <input
                  id="reg-full-name"
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Adınız ve soyadınız"
                  className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm text-[#111318]"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label
                    htmlFor="reg-tc-no"
                    className="block font-mono-code text-[11px] uppercase tracking-[0.1em] text-[#4B5162] mb-1"
                  >
                    T.C. Kimlik Numarası
                  </label>
                  <input
                    id="reg-tc-no"
                    type="text"
                    required
                    maxLength={11}
                    value={tcKimlikNo}
                    onChange={(e) => setTcKimlikNo(e.target.value.replace(/\D/g, ''))}
                    placeholder="11 haneli numara"
                    className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white font-mono-code text-sm text-[#111318]"
                  />
                </div>
                <div>
                  <label
                    htmlFor="reg-phone"
                    className="block font-mono-code text-[11px] uppercase tracking-[0.1em] text-[#4B5162] mb-1"
                  >
                    Telefon Numarası
                  </label>
                  <input
                    id="reg-phone"
                    type="tel"
                    required
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="+90 555 123 45 67"
                    className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm text-[#111318]"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label
                    htmlFor="reg-email"
                    className="block font-mono-code text-[11px] uppercase tracking-[0.1em] text-[#4B5162] mb-1"
                  >
                    E-Posta
                  </label>
                  <input
                    id="reg-email"
                    type="email"
                    required
                    value={regEmail}
                    onChange={(e) => setRegEmail(e.target.value)}
                    placeholder="ad.soyad@eposta.com"
                    className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm text-[#111318]"
                  />
                </div>
                <div>
                  <label
                    htmlFor="reg-password"
                    className="block font-mono-code text-[11px] uppercase tracking-[0.1em] text-[#4B5162] mb-1"
                  >
                    Parola
                  </label>
                  <input
                    id="reg-password"
                    type="password"
                    required
                    minLength={6}
                    value={regPassword}
                    onChange={(e) => setRegPassword(e.target.value)}
                    placeholder="En az 6 karakter"
                    className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm text-[#111318]"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full min-h-[46px] inline-flex items-center justify-center gap-2 rounded-lg bg-[#C81E1E] hover:bg-[#991B1B] text-white font-semibold text-sm transition-colors disabled:opacity-50 cursor-pointer"
              >
                <UserPlus className="w-4 h-4" />
                {submitting ? 'Hesap Oluşturuluyor...' : 'Vatandaş Hesabı Oluştur'}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};
