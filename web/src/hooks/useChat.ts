import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  ChatApiError,
  getDocuments,
  ingestDocuments,
  streamChatMessage,
  type ChatApiResponse,
} from "../services/chatService";
import type {
  ChatFailure,
  ChatMessage,
  ChatStatus,
} from "../types/chat";

const DOCUMENTS_QUERY_KEY = ["documents"] as const;
const ANSWERS_QUERY_KEY = ["ask"] as const;
const ANSWER_CACHE_TIME = 30_000;

type StreamVariables = {
  question: string;
  assistantMessageId: string;
  signal: AbortSignal;
};

type StreamResult = {
  response: ChatApiResponse;
  fromCache: boolean;
};

function toChatFailure(error: unknown): ChatFailure {
  if (error instanceof ChatApiError) {
    return {
      kind: error.kind,
      message: error.message,
      ...(error.status === undefined ? {} : { status: error.status }),
    };
  }

  if (error instanceof Error) {
    return { kind: "unexpected", message: error.message };
  }

  return {
    kind: "unexpected",
    message: "An unexpected error occurred.",
  };
}

export function useChat() {
  const queryClient = useQueryClient();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState<ChatFailure | null>(null);
  const [status, setStatus] = useState<ChatStatus>("idle");
  const [firstTokenLatencyMs, setFirstTokenLatencyMs] = useState<number | null>(
    null,
  );
  const activeController = useRef<AbortController | null>(null);
  const [lastQuestion, setLastQuestion] = useState<string | null>(null);
  const isMounted = useRef(false);

  const documentsQuery = useQuery({
    queryKey: DOCUMENTS_QUERY_KEY,
    queryFn: ({ signal }) => getDocuments(signal),
    staleTime: 30_000,
    retry: (failureCount, queryError) =>
      !(queryError instanceof ChatApiError && queryError.kind === "client") &&
      failureCount < 1,
  });

  const ingestionMutation = useMutation({
    mutationFn: ingestDocuments,
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: DOCUMENTS_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: ANSWERS_QUERY_KEY }),
      ]);
    },
  });

  const streamMutation = useMutation<StreamResult, Error, StreamVariables>({
    mutationFn: async ({ question, assistantMessageId, signal }) => {
      const answerQuery = queryClient.getQueryState<ChatApiResponse>([
        ...ANSWERS_QUERY_KEY,
        question,
      ]);
      const cachedResponse = answerQuery?.data;

      if (
        cachedResponse &&
        !answerQuery.isInvalidated &&
        Date.now() - answerQuery.dataUpdatedAt < ANSWER_CACHE_TIME
      ) {
        return { response: cachedResponse, fromCache: true };
      }

      const response = await streamChatMessage(question, {
        signal,
        onToken: (delta) => {
          if (!isMounted.current) {
            return;
          }
          setStatus("streaming");
          setMessages((current) =>
            current.map((message) =>
              message.id === assistantMessageId
                ? {
                    ...message,
                    content: message.content + delta,
                    status: "streaming",
                  }
                : message,
            ),
          );
        },
        onFirstToken: (latencyMs) => {
          if (isMounted.current) {
            setFirstTokenLatencyMs(latencyMs);
          }
        },
      });

      return { response, fromCache: false };
    },
    retry: false,
  });

  useEffect(() => {
    isMounted.current = true;

    return () => {
      isMounted.current = false;
      activeController.current?.abort();
    };
  }, []);

  async function startRequest(question: string, addUserMessage: boolean) {
    const trimmedQuestion = question.trim();
    if (!trimmedQuestion || activeController.current) {
      return;
    }

    const assistantMessageId = crypto.randomUUID();
    const now = new Date();

    if (addUserMessage) {
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "user",
          content: trimmedQuestion,
          status: "sent",
          createdAt: now,
        },
        {
          id: assistantMessageId,
          role: "assistant",
          content: "",
          status: "streaming",
          createdAt: now,
        },
      ]);
    } else {
      setMessages((current) => [
        ...current,
        {
          id: assistantMessageId,
          role: "assistant",
          content: "",
          status: "streaming",
          createdAt: now,
        },
      ]);
    }

    setLastQuestion(trimmedQuestion);
    setError(null);
    setStatus("connecting");
    setFirstTokenLatencyMs(null);

    const controller = new AbortController();
    activeController.current = controller;

    try {
      const result = await streamMutation.mutateAsync({
        question: trimmedQuestion,
        assistantMessageId,
        signal: controller.signal,
      });

      if (isMounted.current) {
        queryClient.setQueryData(
          [...ANSWERS_QUERY_KEY, trimmedQuestion],
          result.response,
        );
        setMessages((current) =>
          current.map((message) =>
            message.id === assistantMessageId
              ? {
                  ...message,
                  content: result.response.answer,
                  citations: result.response.citations,
                  sources: result.response.sources,
                  status: "sent",
                }
              : message,
          ),
        );
        setStatus("complete");
      }
    } catch (requestError) {
      if (isMounted.current) {
        const wasStopped = controller.signal.aborted;
        const failure = wasStopped ? null : toChatFailure(requestError);

        setMessages((current) =>
          current.map((message) =>
            message.id === assistantMessageId
              ? {
                  ...message,
                  status: wasStopped ? "stopped" : "failed",
                }
              : message,
          ),
        );
        setError(failure);
        setStatus(wasStopped ? "stopped" : "error");
      }
    } finally {
      if (activeController.current === controller) {
        activeController.current = null;
      }
    }
  }

  function sendMessage(question: string) {
    void startRequest(question, true);
  }

  function stopGeneration() {
    activeController.current?.abort();
  }

  function retryLastMessage() {
    if (lastQuestion) {
      void startRequest(lastQuestion, false);
    }
  }

  let statusMessage = "Ready";
  if (status === "connecting") {
    statusMessage = "Connecting to Atlas Copilot...";
  } else if (status === "streaming") {
    statusMessage =
      firstTokenLatencyMs === null
        ? "Waiting for the first answer token..."
        : `Streaming answer · first token in ${firstTokenLatencyMs} ms`;
  } else if (status === "complete") {
    statusMessage = "Answer complete";
  } else if (status === "stopped") {
    statusMessage = "Generation stopped; partial text is preserved.";
  } else if (status === "error") {
    statusMessage = "Generation failed; partial text is preserved.";
  }

  const documentsError = documentsQuery.error ?? ingestionMutation.error;
  const canRetry =
    Boolean(lastQuestion) &&
    !streamMutation.isPending &&
    (status === "error" || status === "stopped") &&
    error?.status !== 409;

  return {
    messages,
    isLoading: streamMutation.isPending,
    error,
    statusMessage,
    sendMessage,
    stopGeneration,
    retryLastMessage,
    canRetry,
    documents: documentsQuery.data,
    isLoadingDocuments: documentsQuery.isPending,
    documentsError: documentsError ? toChatFailure(documentsError) : null,
    isIngesting: ingestionMutation.isPending,
    ingestDocuments: () => ingestionMutation.mutate(),
  };
}
