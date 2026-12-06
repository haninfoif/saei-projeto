# Cliente de integração com a API da Groq para processamento de IA.
# Encapsula as chamadas aos modelos de linguagem (LLM), utilizando carregamento preguiçoso (lazy loading)
# para evitar que a aplicação quebre no boot se a chave de API não estiver configurada no ambiente.
#
# FROZEN SPOT: este cliente é agnóstico ao domínio. Ele não conhece tutoria,
# adaptação, resumo nem acessibilidade: recebe um prompt pronto (montado pelo
# plugin ativo) e devolve o JSON validado no schema Pydantic informado.

import os
from typing import Optional, Type, TypeVar

from groq import Groq
from pydantic import BaseModel

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class GroqClient:
    def __init__(self):
        # GROQ_API_KEY é a primária e GROQ_API_KEY_B é a reserva ("plano B"): se a primária falhar
        # na hora da requisição, o _enviar_prompt tenta a reserva antes de devolver erro ao chamador.
        # As chaves são pegas lá do ambiente do docker, estão localizadas em docker-compose.yml
        chaves = [k for k in (os.getenv("GROQ_API_KEY"), os.getenv("GROQ_API_KEY_B")) if k]
        # dict.fromkeys preserva a ordem e evita tentar duas vezes a mesma chave duplicada
        self._api_keys = list(dict.fromkeys(chaves))
        self._clients = {}

    def _get_client(self, api_key: str) -> Groq:
        """Inicializa e devolve o cliente Groq de uma chave sob demanda (Lazy Loading, um por chave)."""
        # Cria a conexão com a SDK da Groq apenas na primeira utilização e reutiliza nas chamadas seguintes.
        client = self._clients.get(api_key)
        if not client:
            client = Groq(api_key=api_key)
            self._clients[api_key] = client
        return client

    # FROZEN SPOT: conexão, retry/failover entre chaves e encapsulamento de erros.
    def _enviar_prompt(
        self,
        prompt: str,
        response_format: str = "json_object",
        max_tokens: Optional[int] = None
    ) -> str:
        """
        max_token é um optional, visto que a feature do termômetro chama essa quantidade de tokens (feito por william)
        """
        # Sem nenhuma chave configurada não há o que tentar: avisa na hora (como antes).
        if not self._api_keys:
            raise RuntimeError("GROQ_API_KEY não configurada no ambiente.")

        # Parâmetros base da inferência: saída estrita no formato especificado (JSON)
        parametros = {
            "response_format": {"type": response_format},
        }

        # Limite de tokens aplicado apenas quando solicitado explicitamente pelo caso de uso
        if max_tokens is not None:
            parametros["max_tokens"] = max_tokens

        # Tenta cada chave em ordem (primária e depois a reserva). Só devolve erro
        # quando TODAS as chaves configuradas falharem.
        ultimo_erro = None
        for api_key in self._api_keys:
            try:
                # Obtém a conexão ativa com a Groq para esta chave
                client = self._get_client(api_key)

                # Dispara a requisição de inferência
                chat_completion = client.chat.completions.create(
                    messages=[
                        {
                            "role": "user",
                            "content": prompt,
                        }
                    ],
                    # Modelo de alto desempenho para seguir contratos e estruturas de dados rígidas
                    model="qwen/qwen3.8-27b",
                    **parametros
                )

                # Retorna apenas o corpo textual gerado pelo modelo
                return chat_completion.choices[0].message.content

            except Exception as e:
                # Captura falhas de conexão, limites de cota, chave inválida ou indisponibilidade da API:
                # anota o erro e passa para a próxima chave (plano B) antes de desistir.
                ultimo_erro = e
                continue

        # Todas as chaves falharam: encapsula o último erro em RuntimeError para as rotas
        raise RuntimeError(f"Falha na comunicação com a API da IA: {str(ultimo_erro)}")

    # FROZEN SPOT: execução estruturada (JSON estrito validado pelo Pydantic).
    def executar_estruturado(
        self,
        prompt: str,
        schema: Type[SchemaT],
        max_tokens: Optional[int] = None,
    ) -> SchemaT:
        """Envia o prompt pronto do plugin e converte o JSON recebido no schema Pydantic."""
        conteudo_json_str = self._enviar_prompt(
            prompt,
            response_format="json_object",
            max_tokens=max_tokens,
        )
        return schema.model_validate_json(conteudo_json_str)
