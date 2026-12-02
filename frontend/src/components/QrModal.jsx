import { apiUrl } from "../api/client.js";
import { Modal } from "./ui.jsx";

export default function QrModal({ link, onClose }) {
  const src = apiUrl(`/api/links/${link.id}/qr.png`);
  return (
    <Modal title="QR code" onClose={onClose}>
      <img src={src} alt={`QR code for ${link.short_url}`} className="mx-auto h-64 w-64" />
      <p className="mt-3 break-all text-center text-sm text-slate-600">{link.short_url}</p>
      <div className="mt-4 flex justify-center">
        <a className="btn-primary" href={src} download={`qr-${link.code}.png`}>Download PNG</a>
      </div>
    </Modal>
  );
}
