import './globals.css'; // 👉 这句就是丢失的灵魂，千万不能少！
import { Toaster } from 'sonner';

export default function RootLayout({ children }) {
  return (
    <html lang="zh">
      <body>
        {children}
        <Toaster position="top-center" richColors closeButton />
      </body>
    </html>
  );
}
