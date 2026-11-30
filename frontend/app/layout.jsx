import "./globals.css";

export const metadata = {
  title: "DukaanDost - Bolo apni dukaan se, sambhalo apna business",
  description: "A multilingual, voice-first AI business assistant for Indian kirana shopkeepers and retailers.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="hi">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1" />
        {/* Tailwind CDN for standalone CSS rendering */}
        <script src="https://cdn.tailwindcss.com"></script>
        <script dangerouslySetInnerHTML={{
          __html: `
            tailwind.config = {
              theme: {
                extend: {
                  colors: {
                    primary: {
                      DEFAULT: '#1B4D3E',
                      light: '#2D6A4F',
                      dark: '#13392E'
                    },
                    warm: '#FAF8F5'
                  }
                }
              }
            }
          `
        }} />
      </head>
      <body className="min-h-screen bg-[#FAF8F5] text-[#1F2937]">
        {children}
      </body>
    </html>
  );
}
