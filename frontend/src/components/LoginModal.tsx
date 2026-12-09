import React, { useState } from 'react';
import { KeyRound, ShieldCheck, UserPlus, X } from 'lucide-react';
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

  // Citizen Registration fields (anti-fake report identity verification)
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
    <div
      className="fixed inset-0 z-50 bg-slate-950/65 backdrop-blur-xs flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-2xl shadow-2xl border border-slate-200 max-w-lg w-full overflow-hidden max-h-[92vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="bg-[#0F172A] text-white px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="w-5 h-5 text-sky-400" />
            <div>
              <h2 className="font-bold text-base">AFLOS Hesap Girişi</h2>
              <p className="text-xs text-slate-400">
                Sahte ihbarları önlemek için tüm işlemler doğrulanmış hesapla yapılır
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white cursor-pointer"
            aria-label="Kapat"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Mode Tabs */}
        <div className="grid grid-cols-2 border-b border-slate-200 bg-slate-50">
          <button
            type="button"
            onClick={() => {
              setMode('login');
              setError(null);
            }}
            className={`py-3 text-xs font-extrabold uppercase tracking-wider transition-colors cursor-pointer ${
              mode === 'login'
                ? 'bg-white text-[#2563EB] border-b-2 border-[#2563EB]'
                : 'text-slate-500 hover:text-slate-800'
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
            className={`py-3 text-xs font-extrabold uppercase tracking-wider transition-colors cursor-pointer ${
              mode === 'register'
                ? 'bg-white text-[#2563EB] border-b-2 border-[#2563EB]'
                : 'text-slate-500 hover:text-slate-800'
            }`}
          >
            Vatandaş Kaydı
          </button>
        </div>

        <div className="p-6 space-y-5">
          {error && (
            <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs font-semibold">
              {error}
            </div>
          )}

          {mode === 'login' ? (
            <>
              <form onSubmit={handleLoginSubmit} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                    E-Posta Adresi
                  </label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
                    placeholder="ornek@aflos.org"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                    Parola
                  </label>
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
                    placeholder="••••••••"
                  />
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full min-h-[48px] inline-flex items-center justify-center gap-2 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white font-bold text-sm transition-colors disabled:opacity-50 cursor-pointer"
                >
                  <KeyRound className="w-4 h-4" />
                  {submitting ? 'Doğrulanıyor...' : 'Giriş Yap'}
                </button>
              </form>

              <div className="pt-4 border-t border-slate-200 space-y-2.5">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
                    Kayıtlı Test Hesapları
                  </p>
                  <span className="text-[11px] font-mono-code text-slate-400">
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
                      className="text-left p-2.5 rounded-xl border border-slate-200 hover:border-[#2563EB] hover:bg-blue-50/50 transition-all cursor-pointer"
                    >
                      <div className="text-xs font-bold text-slate-900">{ROLE_LABELS[u.role]}</div>
                      <div className="text-[11px] font-medium text-slate-600">{u.full_name}</div>
                      <div className="text-[10px] text-slate-400 truncate">{u.email}</div>
                    </button>
                  ))}
                </div>
              </div>
            </>
          ) : (
            <form onSubmit={handleRegisterSubmit} className="space-y-3.5">
              <p className="text-xs text-slate-500 leading-relaxed">
                Vatandaş hesabı oluşturarak kendi yardım taleplerinizi bildirebilir ve durumlarını
                takip edebilirsiniz. T.C. Kimlik Numarası doğrulaması cihaz üzerinde algoritmik
                olarak yapılır.
              </p>

              <div>
                <label className="block text-xs font-bold text-slate-600 mb-1">Ad Soyad</label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Adınız ve soyadınız"
                  className="w-full h-11 px-3.5 rounded-xl border border-slate-300 text-sm"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-600 mb-1">
                    T.C. Kimlik Numarası
                  </label>
                  <input
                    type="text"
                    required
                    maxLength={11}
                    value={tcKimlikNo}
                    onChange={(e) => setTcKimlikNo(e.target.value.replace(/\D/g, ''))}
                    placeholder="11 haneli numara"
                    className="w-full h-11 px-3.5 rounded-xl border border-slate-300 font-mono-code text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-600 mb-1">
                    Telefon Numarası
                  </label>
                  <input
                    type="tel"
                    required
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="+90 555 123 45 67"
                    className="w-full h-11 px-3.5 rounded-xl border border-slate-300 text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-600 mb-1">E-Posta</label>
                  <input
                    type="email"
                    required
                    value={regEmail}
                    onChange={(e) => setRegEmail(e.target.value)}
                    placeholder="ad.soyad@eposta.com"
                    className="w-full h-11 px-3.5 rounded-xl border border-slate-300 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-600 mb-1">Parola</label>
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={regPassword}
                    onChange={(e) => setRegPassword(e.target.value)}
                    placeholder="En az 6 karakter"
                    className="w-full h-11 px-3.5 rounded-xl border border-slate-300 text-sm"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full min-h-[48px] inline-flex items-center justify-center gap-2 rounded-xl bg-[#16A34A] hover:bg-emerald-700 text-white font-bold text-sm transition-colors disabled:opacity-50 cursor-pointer"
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
