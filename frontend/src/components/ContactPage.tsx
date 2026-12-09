import React, { useState } from 'react';
import { CheckCircle2, Clock, Mail, MapPin, Phone, Send } from 'lucide-react';

export const ContactPage: React.FC = () => {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [subject, setSubject] = useState('Koordinasyon ve Destek');
  const [message, setMessage] = useState('');
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!fullName.trim() || !email.trim() || !message.trim()) return;
    setSubmitted(true);
  };

  return (
    <div className="space-y-8">
      <section className="rounded-3xl bg-gradient-to-br from-[#0F172A] via-[#1E293B] to-[#0F172A] text-white p-7 sm:p-10 shadow-lg border border-slate-800">
        <div className="max-w-3xl space-y-3">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/20 border border-emerald-400/30 text-emerald-200 text-xs font-bold">
            <Clock className="w-3.5 h-3.5" /> 7/24 Kriz Masası İletişim Hattı
          </div>
          <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight">İletişim</h1>
          <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
            Kurumsal iş birliği, lojistik destek, gönüllü koordinasyonu veya teknik bildirimler için
            ekibimize doğrudan ulaşabilirsiniz.
          </p>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Contact Info Cards */}
        <div className="lg:col-span-5 space-y-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs flex items-start gap-4">
            <div className="w-11 h-11 rounded-xl bg-red-50 border border-red-200 text-[#DC2626] flex items-center justify-center shrink-0">
              <Phone className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xs font-bold uppercase text-slate-400">Acil Koordinasyon Hattı</div>
              <div className="text-base font-extrabold text-slate-900 mt-0.5">+90 312 000 11 22</div>
              <p className="text-xs text-slate-500 mt-1">
                Afet durumlarında 7 gün 24 saat aktif kriz masası yönlendirme hattı.
              </p>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs flex items-start gap-4">
            <div className="w-11 h-11 rounded-xl bg-blue-50 border border-blue-200 text-[#2563EB] flex items-center justify-center shrink-0">
              <Mail className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xs font-bold uppercase text-slate-400">Kurumsal E-Posta</div>
              <div className="text-base font-extrabold text-slate-900 mt-0.5">
                koordinasyon@aflos.org
              </div>
              <p className="text-xs text-slate-500 mt-1">
                STK akreditasyonu, depo entegrasyonu ve teknik destek talepleri için.
              </p>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs flex items-start gap-4">
            <div className="w-11 h-11 rounded-xl bg-emerald-50 border border-emerald-200 text-[#16A34A] flex items-center justify-center shrink-0">
              <MapPin className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xs font-bold uppercase text-slate-400">Operasyon Merkezi</div>
              <div className="text-base font-extrabold text-slate-900 mt-0.5">
                Ankara · Ulusal Lojistik Koordinasyon Yerleşkesi
              </div>
              <p className="text-xs text-slate-500 mt-1">
                Hatay, Kahramanmaraş, Gaziantep, Malatya ve Adana saha merkezleriyle bağlantılı.
              </p>
            </div>
          </div>
        </div>

        {/* Contact Form */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 p-6 sm:p-7 shadow-xs">
          {submitted ? (
            <div className="py-10 text-center space-y-4">
              <div className="w-14 h-14 rounded-2xl bg-emerald-50 border border-emerald-200 text-[#16A34A] flex items-center justify-center mx-auto">
                <CheckCircle2 className="w-7 h-7" />
              </div>
              <h2 className="text-xl font-extrabold text-slate-900">Mesajınız İletildi</h2>
              <p className="text-sm text-slate-600 max-w-md mx-auto">
                Teşekkürler {fullName}. Bildiriminiz koordinasyon ekibimize ulaştı, en kısa sürede{' '}
                <strong>{email}</strong> adresine dönüş yapılacaktır.
              </p>
              <button
                type="button"
                onClick={() => {
                  setSubmitted(false);
                  setFullName('');
                  setEmail('');
                  setMessage('');
                }}
                className="min-h-[46px] px-5 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white text-sm font-bold cursor-pointer"
              >
                Yeni Mesaj Gönder
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <h2 className="text-lg font-extrabold text-slate-900">Bize Yazın</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Acil yardım talepleri için lütfen İhtiyaç Bildir ekranını kullanın.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-600 mb-1.5">Ad Soyad</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Adınız ve soyadınız"
                    className="w-full h-11 px-3.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-600 mb-1.5">E-Posta</label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="ornek@kurum.org"
                    className="w-full h-11 px-3.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-600 mb-1.5">Konu</label>
                <select
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className="w-full py-2.5 px-3.5 rounded-xl border border-slate-300 bg-white text-sm font-semibold"
                >
                  <option value="Koordinasyon ve Destek">Koordinasyon ve Destek</option>
                  <option value="Lojistik ve Araç Katkısı">Lojistik ve Araç Katkısı</option>
                  <option value="Depo ve Stok İş Birliği">Depo ve Stok İş Birliği</option>
                  <option value="Teknik Bildirim">Teknik Bildirim</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-600 mb-1.5">Mesajınız</label>
                <textarea
                  rows={4}
                  required
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  placeholder="Mesajınızı buraya yazabilirsiniz..."
                  className="w-full p-3.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
                />
              </div>

              <button
                type="submit"
                className="min-h-[48px] px-6 rounded-xl bg-[#2563EB] hover:bg-blue-700 text-white font-extrabold text-sm inline-flex items-center gap-2 cursor-pointer transition-colors"
              >
                <Send className="w-4 h-4" /> Mesajı Gönder
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};
