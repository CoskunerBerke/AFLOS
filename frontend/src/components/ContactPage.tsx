import React, { useState } from 'react';
import { ArrowRight, CheckCircle2 } from 'lucide-react';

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
    <div className="w-full">
      <section className="bg-[#0B0D12] text-[#FAF9F6] border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 lg:py-20 space-y-4">
          <div className="flex items-center gap-3">
            <span className="w-8 h-px bg-[#E53935]" />
            <span className="font-mono-code text-xs uppercase tracking-[0.2em] text-white/60">
              7/24 Kriz Masası İletişim Hattı
            </span>
          </div>
          <h1 className="text-3xl sm:text-4xl lg:text-5xl font-bold tracking-tight">İletişim</h1>
          <p className="text-sm sm:text-base text-white/65 leading-relaxed max-w-2xl">
            Kurumsal iş birliği, lojistik destek, gönüllü koordinasyonu veya teknik bildirimler için
            ekibimize doğrudan ulaşabilirsiniz.
          </p>
        </div>
      </section>

      <section className="bg-[#F2F0EA] py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          <div className="lg:col-span-5 bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] divide-y divide-[#E5E1D8]">
            <div className="p-6 space-y-1.5">
              <div className="font-mono-code text-[11px] uppercase tracking-[0.16em] text-[#C81E1E]">
                01 / Acil Koordinasyon Hattı
              </div>
              <div className="text-lg font-bold font-mono-code text-[#111318]">
                +90 312 000 11 22
              </div>
              <p className="text-xs text-[#4B5162] leading-relaxed">
                Afet durumlarında 7 gün 24 saat aktif kriz masası yönlendirme hattı.
              </p>
            </div>

            <div className="p-6 space-y-1.5">
              <div className="font-mono-code text-[11px] uppercase tracking-[0.16em] text-[#C81E1E]">
                02 / Kurumsal E-Posta
              </div>
              <div className="text-base font-bold text-[#111318]">koordinasyon@aflos.org</div>
              <p className="text-xs text-[#4B5162] leading-relaxed">
                STK akreditasyonu, depo entegrasyonu ve teknik destek talepleri için.
              </p>
            </div>

            <div className="p-6 space-y-1.5">
              <div className="font-mono-code text-[11px] uppercase tracking-[0.16em] text-[#C81E1E]">
                03 / Operasyon Merkezi
              </div>
              <div className="text-base font-bold text-[#111318]">
                Ankara · Ulusal Lojistik Koordinasyon Yerleşkesi
              </div>
              <p className="text-xs text-[#4B5162] leading-relaxed">
                Hatay, Kahramanmaraş, Gaziantep, Malatya ve Adana saha merkezleriyle bağlantılı.
              </p>
            </div>
          </div>

          <div className="lg:col-span-7 bg-[#FAF9F6] rounded-xl border border-[#DAD6CC] p-6 sm:p-8">
            {submitted ? (
              <div className="py-10 text-center space-y-4">
                <CheckCircle2 className="w-9 h-9 text-[#15803D] mx-auto" />
                <h2 className="text-xl font-bold text-[#111318]">Mesajınız İletildi</h2>
                <p className="text-sm text-[#4B5162] max-w-md mx-auto">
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
                  className="min-h-[44px] px-5 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] text-sm font-semibold cursor-pointer transition-colors"
                >
                  Yeni Mesaj Gönder
                </button>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-5">
                <div className="border-b border-[#E5E1D8] pb-4">
                  <h2 className="text-lg font-bold text-[#111318]">Bize Yazın</h2>
                  <p className="text-xs text-[#4B5162] mt-1">
                    Acil yardım talepleri için lütfen giriş yaptıktan sonra İhtiyaç Bildir ekranını
                    kullanın.
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label
                      htmlFor="contact-full-name"
                      className="block font-mono-code text-[11px] uppercase tracking-[0.12em] text-[#4B5162] mb-1.5"
                    >
                      Ad Soyad
                    </label>
                    <input
                      id="contact-full-name"
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Adınız ve soyadınız"
                      className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm text-[#111318] focus:outline-none focus:border-[#111318]"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="contact-email"
                      className="block font-mono-code text-[11px] uppercase tracking-[0.12em] text-[#4B5162] mb-1.5"
                    >
                      E-Posta
                    </label>
                    <input
                      id="contact-email"
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="ornek@kurum.org"
                      className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm text-[#111318] focus:outline-none focus:border-[#111318]"
                    />
                  </div>
                </div>

                <div>
                  <label
                    htmlFor="contact-subject"
                    className="block font-mono-code text-[11px] uppercase tracking-[0.12em] text-[#4B5162] mb-1.5"
                  >
                    Konu
                  </label>
                  <select
                    id="contact-subject"
                    value={subject}
                    onChange={(e) => setSubject(e.target.value)}
                    className="w-full h-11 px-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm font-medium text-[#111318] focus:outline-none focus:border-[#111318]"
                  >
                    <option value="Koordinasyon ve Destek">Koordinasyon ve Destek</option>
                    <option value="Lojistik ve Araç Katkısı">Lojistik ve Araç Katkısı</option>
                    <option value="Depo ve Stok İş Birliği">Depo ve Stok İş Birliği</option>
                    <option value="Teknik Bildirim">Teknik Bildirim</option>
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="contact-message"
                    className="block font-mono-code text-[11px] uppercase tracking-[0.12em] text-[#4B5162] mb-1.5"
                  >
                    Mesajınız
                  </label>
                  <textarea
                    id="contact-message"
                    rows={4}
                    required
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    placeholder="Mesajınızı buraya yazabilirsiniz..."
                    className="w-full p-3.5 rounded-lg border border-[#DAD6CC] bg-white text-sm text-[#111318] focus:outline-none focus:border-[#111318]"
                  />
                </div>

                <button
                  type="submit"
                  className="min-h-[46px] px-6 rounded-lg bg-[#111318] hover:bg-[#1E222B] text-[#FAF9F6] font-semibold text-sm inline-flex items-center gap-2 transition-colors cursor-pointer"
                >
                  Mesajı Gönder <ArrowRight className="w-4 h-4" />
                </button>
              </form>
            )}
          </div>
        </div>
      </section>
    </div>
  );
};
