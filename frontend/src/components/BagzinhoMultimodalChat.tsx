import React, { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  Camera,
  FileAudio,
  Loader2,
  Mic,
  RefreshCw,
  Send,
  ShieldCheck,
  Square,
  X,
} from "lucide-react";
import {
  api,
  BagzinhoChatResponse,
  BagzinhoChatState,
  OnboardingResult,
} from "../api";
import { BagzinhoAvatar } from "./BagzinhoAvatar";

interface Props {
  restauranteId: number;
  mode: "diagnostic" | "consultant";
  contextQuestion?: string | null;
  onConsumeContextQuestion?: () => void;
  onStateChange?: (res: BagzinhoChatResponse) => void;
  onCompleted?: (result: OnboardingResult) => void;
  onGoToAccount?: (result: OnboardingResult) => void;
  onNotify?: (msg: string, type?: "success" | "error") => void;
}

interface ChatBubble {
  id: string;
  sender: "bagzinho" | "partner";
  text: string;
  imagePreviewUrl?: string;
  audioPreviewUrl?: string;
  mediaUnderstanding?: string | null;
  ragBadges?: string[];
  guardrail?: boolean;
  actionResult?: OnboardingResult | null;
}

interface PendingAttachment {
  base64: string;
  mimeType: string;
  previewUrl: string;
  kind: "image" | "audio";
  name: string;
}

function fileToBase64(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = String(reader.result || "");
      const idx = result.indexOf(",");
      resolve(idx >= 0 ? result.slice(idx + 1) : result);
    };
    reader.onerror = () => reject(new Error("Falha ao ler arquivo de mídia."));
    reader.readAsDataURL(blob);
  });
}

export const BagzinhoMultimodalChat: React.FC<Props> = ({
  restauranteId,
  mode,
  contextQuestion,
  onConsumeContextQuestion,
  onStateChange,
  onCompleted,
  onGoToAccount,
  onNotify,
}) => {
  const [messages, setMessages] = useState<ChatBubble[]>([]);
  const [chatState, setChatState] = useState<BagzinhoChatState | null>(null);
  const [progress, setProgress] = useState<{ answered: number; total: number }>({
    answered: mode === "consultant" ? 5 : 0,
    total: 5,
  });
  const [quickReplies, setQuickReplies] = useState<string[]>([]);
  const [inputText, setInputText] = useState("");
  const [busy, setBusy] = useState(false);

  // Anexos e gravação de áudio
  const [pendingMedia, setPendingMedia] = useState<PendingAttachment | null>(null);
  const [recording, setRecording] = useState(false);
  const [recordSeconds, setRecordSeconds] = useState(0);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const recordTimerRef = useRef<number | null>(null);
  const recordingIntentRef = useRef<"stop" | "cancel">("stop");
  const recordSecondsRef = useRef<number>(0);

  const imageInputRef = useRef<HTMLInputElement | null>(null);
  const audioInputRef = useRef<HTMLInputElement | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  const cancelRecording = () => {
    recordingIntentRef.current = "cancel";
    audioChunksRef.current = [];
    if (recordTimerRef.current) {
      window.clearInterval(recordTimerRef.current);
      recordTimerRef.current = null;
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop());
      mediaStreamRef.current = null;
    }
    recordSecondsRef.current = 0;
    setRecording(false);
    setRecordSeconds(0);
  };

  const initChat = async () => {
    cancelRecording();
    setBusy(true);
    setPendingMedia(null);
    try {
      const res = await api.bagzinhoChat(restauranteId, {
        message: null,
        state: null,
        persist_on_complete: true,
        mode,
      });
      setMessages([
        {
          id: `bg-init-${Date.now()}`,
          sender: "bagzinho",
          text: res.reply,
        },
      ]);
      setChatState(res.state);
      setProgress(res.progress);
      setQuickReplies(res.quick_replies || []);
      onStateChange?.(res);
    } catch (err: any) {
      onNotify?.(err.message || "Erro ao conectar com o Bagzinho.", "error");
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    initChat();
  }, [restauranteId, mode]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy, pendingMedia]);

  useEffect(() => {
    return () => {
      cancelRecording();
    };
  }, []);

  const dispatchTurn = async (textOverride?: string, mediaOverride?: PendingAttachment | null) => {
    const cleanText = (textOverride !== undefined ? textOverride : inputText).trim();
    const mediaToSend = mediaOverride !== undefined ? mediaOverride : pendingMedia;

    if ((!cleanText && !mediaToSend) || busy) return;

    const partnerBubble: ChatBubble = {
      id: `p-${Date.now()}`,
      sender: "partner",
      text:
        cleanText ||
        (mediaToSend?.kind === "image"
          ? "Foto enviada para análise do salão"
          : "Áudio de voz enviado"),
      imagePreviewUrl: mediaToSend?.kind === "image" ? mediaToSend.previewUrl : undefined,
      audioPreviewUrl: mediaToSend?.kind === "audio" ? mediaToSend.previewUrl : undefined,
    };

    setMessages((prev) => [...prev, partnerBubble]);
    if (textOverride === undefined) setInputText("");
    setPendingMedia(null);
    setBusy(true);

    try {
      const res = await api.bagzinhoChat(restauranteId, {
        message: cleanText || null,
        state: chatState,
        persist_on_complete: true,
        mode,
        attachment_base64: mediaToSend?.base64 || null,
        attachment_mime_type: mediaToSend?.mimeType || null,
      });

      const ragIds = (res.rag_citations || [])
        .map((c) => c.id)
        .filter(Boolean);

      setMessages((prev) => [
        ...prev,
        {
          id: `bg-${Date.now()}`,
          sender: "bagzinho",
          text: res.reply,
          mediaUnderstanding: res.media_understanding,
          ragBadges: ragIds,
          guardrail: Boolean(res.guardrail_triggered),
          actionResult: res.diagnosis_result || null,
        },
      ]);
      setChatState(res.state);
      setProgress(res.progress);
      setQuickReplies(res.quick_replies || []);
      onStateChange?.(res);

      if (res.diagnosis_result) {
        onCompleted?.(res.diagnosis_result);
      }
      if (res.human_escalated) {
        onNotify?.("Solicitação registrada para retorno do time comercial iFood.");
      }
    } catch (err: any) {
      const errMsg = err.message || "Não foi possível enviar sua mensagem.";
      onNotify?.(errMsg, "error");
      setMessages((prev) => [
        ...prev,
        {
          id: `bg-err-${Date.now()}`,
          sender: "bagzinho",
          text: "Tive uma instabilidade momentânea para registrar sua última resposta. Pode me reenviar por favor?",
        },
      ]);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (contextQuestion && chatState && !busy) {
      const q = contextQuestion;
      onConsumeContextQuestion?.();
      dispatchTurn(q, null);
    }
  }, [contextQuestion, chatState]);

  const handleFilePick = async (
    e: React.ChangeEvent<HTMLInputElement>,
    kind: "image" | "audio"
  ) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (file.size > 7.5 * 1024 * 1024) {
      onNotify?.("Arquivo muito grande. Escolha mídia de até 7 MB.", "error");
      return;
    }
    try {
      const b64 = await fileToBase64(file);
      const previewUrl = URL.createObjectURL(file);
      const mimeType =
        file.type || (kind === "image" ? "image/jpeg" : "audio/mp3");
      setPendingMedia({
        base64: b64,
        mimeType,
        previewUrl,
        kind,
        name: file.name,
      });
    } catch (err: any) {
      onNotify?.(err.message || "Falha ao carregar anexo.", "error");
    }
  };

  const startRecording = async () => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      onNotify?.("Seu navegador não suporta gravação direta. Use o botão Anexar áudio.", "error");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeCandidate = MediaRecorder.isTypeSupported("audio/webm")
        ? "audio/webm"
        : "audio/ogg";
      const recorder = new MediaRecorder(stream, { mimeType: mimeCandidate });
      recordingIntentRef.current = "stop";
      audioChunksRef.current = [];
      recordSecondsRef.current = 0;
      mediaStreamRef.current = stream;

      recorder.ondataavailable = (ev) => {
        if (recordingIntentRef.current === "cancel") return;
        if (ev.data.size > 0) audioChunksRef.current.push(ev.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        if (mediaStreamRef.current === stream) {
          mediaStreamRef.current = null;
        }
        if (recordTimerRef.current) {
          window.clearInterval(recordTimerRef.current);
          recordTimerRef.current = null;
        }
        const intent = recordingIntentRef.current;
        const chunks = [...audioChunksRef.current];
        const durationSec = recordSecondsRef.current;
        audioChunksRef.current = [];
        recordSecondsRef.current = 0;
        setRecording(false);
        setRecordSeconds(0);

        if (intent === "cancel" || !chunks.length) return;

        const actualMime =
          (recorder.mimeType || mimeCandidate).split(";")[0].trim() || "audio/webm";
        const blob = new Blob(chunks, { type: actualMime });
        if (blob.size === 0) return;

        try {
          const b64 = await fileToBase64(blob);
          const previewUrl = URL.createObjectURL(blob);
          const mm = String(Math.floor(durationSec / 60)).padStart(2, "0");
          const ss = String(durationSec % 60).padStart(2, "0");
          setPendingMedia({
            base64: b64,
            mimeType: actualMime,
            previewUrl,
            kind: "audio",
            name: `Áudio gravado (${mm}:${ss})`,
          });
        } catch (err: any) {
          onNotify?.(err.message || "Falha ao processar áudio gravado.", "error");
        }
      };
      mediaRecorderRef.current = recorder;
      recorder.start();
      setRecording(true);
      setRecordSeconds(0);
      recordTimerRef.current = window.setInterval(() => {
        recordSecondsRef.current += 1;
        setRecordSeconds((s) => s + 1);
      }, 1000);
    } catch {
      onNotify?.("Permissão de microfone negada. Você pode enviar arquivo pelo ícone de áudio.", "error");
    }
  };

  const finishRecording = () => {
    recordingIntentRef.current = "stop";
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    } else {
      cancelRecording();
    }
  };

  return (
    <div className="flex h-full w-full flex-col overflow-hidden bg-white">
      {/* Header compacto do Chat */}
      <div className="flex shrink-0 items-center justify-between border-b border-[#EBEBEB] bg-[#FAFAFA] px-5 py-3">
        <div className="flex items-center gap-3">
          <BagzinhoAvatar size="sm" showStatusDot />
          <div>
            <p className="text-xs font-extrabold text-[#1A1A1A]">
              Bagzinho · {mode === "diagnostic" ? "Diagnóstico Comer Fora" : "Consultor de Implantação"}
            </p>
            <p className="text-[11px] text-[#717171]">
              {mode === "diagnostic"
                ? `Texto, áudio ou foto do salão · ${progress.answered}/${progress.total} confirmações`
                : "Tire dúvidas por texto, envie áudio ou foto das mesas e QR Code"}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2.5">
          {mode === "diagnostic" && (
            <div className="hidden sm:block h-2 w-24 overflow-hidden rounded-full bg-neutral-200">
              <div
                className="h-full rounded-full bg-[#EA1D2C] transition-all duration-300"
                style={{
                  width: `${Math.round((progress.answered / Math.max(1, progress.total)) * 100)}%`,
                }}
              />
            </div>
          )}
          <button
            type="button"
            onClick={initChat}
            className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-[#DCDCDC] bg-white px-2.5 py-1 text-[11px] font-bold text-[#3E3E3E] hover:border-[#EA1D2C] hover:text-[#EA1D2C]"
          >
            <RefreshCw className="h-3 w-3" />
            Reiniciar
          </button>
        </div>
      </div>

      {/* Área de Mensagens */}
      <div className="flex-1 space-y-4 overflow-y-auto bg-[#F8F8F8] px-5 py-5 lg:px-7">
        {messages.map((m) =>
          m.sender === "bagzinho" ? (
            <div key={m.id} className="flex items-start gap-2.5 max-w-[88%] lg:max-w-[78%]">
              <BagzinhoAvatar size="sm" className="mt-0.5" />
              <div
                className={`rounded-2xl rounded-tl-none border px-4 py-3 text-xs leading-relaxed shadow-2xs ${
                  m.guardrail
                    ? "border-amber-200 bg-amber-50/90 text-amber-950"
                    : "border-[#EBEBEB] bg-white text-[#1A1A1A]"
                }`}
              >
                <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[10px] font-extrabold uppercase tracking-wide text-[#EA1D2C]">
                    Bagzinho
                  </span>
                  {m.ragBadges && m.ragBadges.length > 0 && (
                    <span className="inline-flex items-center gap-1 rounded bg-[#F7F7F7] px-1.5 py-0.5 text-[10px] font-bold text-[#717171]">
                      <ShieldCheck className="h-2.5 w-2.5 text-emerald-600" />
                      {m.ragBadges.join(" · ")}
                    </span>
                  )}
                </div>
                {m.mediaUnderstanding && (
                  <p className="mb-2 rounded-lg border border-[#EBEBEB] bg-[#FAFAFA] px-2.5 py-1.5 text-[11px] italic text-[#3E3E3E]">
                    Leitura da mídia: {m.mediaUnderstanding}
                  </p>
                )}
                <p className="whitespace-pre-wrap">{m.text}</p>
                {m.actionResult &&
                  onGoToAccount &&
                  m.actionResult.eligibility?.status_elegibilidade !== "nao_elegivel_dark_kitchen" && (
                    <div className="mt-3 border-t border-[#EBEBEB] pt-3">
                      <button
                        type="button"
                        onClick={() => onGoToAccount(m.actionResult!)}
                        className="ifood-btn-primary w-full justify-center py-2.5 text-xs"
                      >
                        Acessar minha conta com meu diagnóstico e plano
                        <ArrowRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  )}
              </div>
            </div>
          ) : (
            <div key={m.id} className="ml-auto flex max-w-[82%] lg:max-w-[70%] justify-end">
              <div className="rounded-2xl rounded-tr-none bg-[#18181B] px-4 py-3 text-xs leading-relaxed text-white shadow-2xs space-y-2">
                {m.imagePreviewUrl && (
                  <img
                    src={m.imagePreviewUrl}
                    alt="Foto enviada ao Bagzinho"
                    className="max-h-48 w-auto rounded-xl border border-white/15 object-cover"
                  />
                )}
                {m.audioPreviewUrl && (
                  <audio controls src={m.audioPreviewUrl} className="h-8 w-56 max-w-full" />
                )}
                {m.text && <p className="whitespace-pre-wrap">{m.text}</p>}
              </div>
            </div>
          )
        )}

        {busy && (
          <div className="flex items-center gap-2.5">
            <BagzinhoAvatar size="sm" />
            <div className="inline-flex items-center gap-2 rounded-2xl border border-[#EBEBEB] bg-white px-3.5 py-2.5 text-xs text-[#717171]">
              <Loader2 className="h-3.5 w-3.5 animate-spin text-[#EA1D2C]" />
              Bagzinho está analisando...
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Rodapé Multimodal */}
      <div className="shrink-0 border-t border-[#EBEBEB] bg-white px-5 py-3.5 lg:px-7 space-y-2.5">
        {quickReplies.length > 0 && !recording && (
          <div className="flex flex-wrap gap-1.5">
            {quickReplies.map((qr) => (
              <button
                key={qr}
                type="button"
                disabled={busy}
                onClick={() => dispatchTurn(qr, null)}
                className="cursor-pointer rounded-full border border-[#F8C5CC] bg-[#FEF2F2] px-3 py-1 text-[11px] font-bold text-[#C81422] transition hover:bg-[#EA1D2C] hover:text-white disabled:opacity-50"
              >
                {qr}
              </button>
            ))}
          </div>
        )}

        {/* Prévia de anexo antes do envio */}
        {pendingMedia && (
          <div className="flex items-center justify-between gap-3 rounded-xl border border-[#EBEBEB] bg-[#FAFAFA] p-2.5 text-xs">
            <div className="flex items-center gap-2.5 min-w-0">
              {pendingMedia.kind === "image" ? (
                <img
                  src={pendingMedia.previewUrl}
                  alt="Prévia da foto"
                  className="h-11 w-11 rounded-lg object-cover border border-[#DCDCDC]"
                />
              ) : (
                <audio controls src={pendingMedia.previewUrl} className="h-8 w-48" />
              )}
              <span className="truncate font-semibold text-[#1A1A1A]">{pendingMedia.name}</span>
            </div>
            <button
              type="button"
              onClick={() => setPendingMedia(null)}
              aria-label="Remover anexo"
              className="cursor-pointer rounded-lg p-1 text-[#717171] hover:bg-neutral-200 hover:text-[#EA1D2C]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Inputs ocultos de foto e áudio */}
        <input
          ref={imageInputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => handleFilePick(e, "image")}
        />
        <input
          ref={audioInputRef}
          type="file"
          accept="audio/*"
          className="hidden"
          onChange={(e) => handleFilePick(e, "audio")}
        />

        {recording ? (
          <div className="flex items-center justify-between gap-3 rounded-xl border border-[#F8C5CC] bg-[#FEF2F2] px-4 py-2.5">
            <div className="flex items-center gap-2.5 text-xs font-bold text-[#C81422]">
              <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-[#EA1D2C]" />
              Gravando áudio ({String(Math.floor(recordSeconds / 60)).padStart(2, "0")}:
              {String(recordSeconds % 60).padStart(2, "0")})...
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={cancelRecording}
                className="cursor-pointer rounded-lg border border-[#DCDCDC] bg-white px-3 py-1.5 text-xs font-bold text-[#3E3E3E]"
              >
                Cancelar
              </button>
              <button
                type="button"
                onClick={finishRecording}
                className="ifood-btn-primary min-h-[34px] px-3.5 py-1.5 text-xs"
              >
                <Square className="h-3 w-3 fill-current" />
                Parar
              </button>
            </div>
          </div>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              dispatchTurn();
            }}
            className="flex items-center gap-2"
          >
            <button
              type="button"
              onClick={() => imageInputRef.current?.click()}
              disabled={busy}
              title="Enviar foto do salão, fachada ou QR Code"
              aria-label="Enviar foto"
              className="flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] text-[#3E3E3E] transition hover:border-[#EA1D2C] hover:text-[#EA1D2C]"
            >
              <Camera className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={startRecording}
              disabled={busy}
              title="Gravar mensagem de áudio"
              aria-label="Gravar áudio"
              className="flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] text-[#3E3E3E] transition hover:border-[#EA1D2C] hover:text-[#EA1D2C]"
            >
              <Mic className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => audioInputRef.current?.click()}
              disabled={busy}
              title="Anexar arquivo de áudio (.mp3, .wav, .ogg)"
              aria-label="Anexar arquivo de áudio"
              className="hidden sm:flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-xl border border-[#DCDCDC] bg-[#FAFAFA] text-[#3E3E3E] transition hover:border-[#EA1D2C] hover:text-[#EA1D2C]"
            >
              <FileAudio className="h-4 w-4" />
            </button>
            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder={
                mode === "diagnostic"
                  ? "Digite, grave áudio ou envie uma foto do salão..."
                  : "Envie sua dúvida em texto, áudio ou foto do salão/QR Code..."
              }
              className="ifood-input flex-1 py-2.5 text-xs"
            />
            <button
              type="submit"
              disabled={busy || (!inputText.trim() && !pendingMedia)}
              className="ifood-btn-primary h-10 min-h-[40px] px-4 text-xs disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              Enviar
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
