import "./globals.css";

export const metadata = {
  title: "Percision Credit Repair",
  description: "Professional credit repair — automated dispute pipeline powered by FCRA compliance.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
