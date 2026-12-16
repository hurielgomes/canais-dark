# Explainer Code — Fase 2: enquadramento e compatibilidade dos estilos

## O que foi corrigido

- Corrigido o HTML do job de teste do GPS: removida a translação `translate(-500, -420)` que deslocava a ilustração para fora do quadro depois de o desenho já ter sido posicionado e escalado.
- O contrato de geração agora define claramente a origem do canvas (canto superior esquerdo), diferencia coordenadas locais de coordenadas centradas e proíbe transformações duplicadas.
- O prompt do agente exige preservar os helpers originais de enquadramento/câmera do demo e revisar os limites dos objetos, não apenas os textos.
- A checagem estática reprova o deslocamento conhecido `translate(-500, -420)` antes de chamar o QA no navegador.
- A checagem aceita tanto `stage.start(...)` quanto `st.start(...)`, pois os demos oficiais usam ambos os nomes de instância.
- O importmap agora é obrigatório somente quando o HTML realmente importa Three.js. Alguns estilos oficiais não usam Three.js e não possuem importmap; exigir esse bloco em todos eles causava reprovação indevida.
- Incluído `explainer_code/agente/auditar_estilos.py`, que verifica os arquivos, metadados, runtime, importmap quando necessário, suporte declarado aos dois formatos e limites de tamanho para anexos do Bridge.

## Auditoria da biblioteca

Resultado da auditoria estrutural executada sobre a biblioteca integrada:

- Estilos encontrados: 132
- Aprovados estruturalmente: 132
- Reprovados: 0
- Verificação visual automática dos 132 demos: não realizada nesta auditoria.

Os 132 estilos declaram suporte a 16:9 e 9:16. Isso não significa que todos foram aprovados visualmente em Chromium; cada novo HTML produzido pelo MyHub ainda precisa passar pelo QA e por inspeção de quadros nos formatos que serão publicados.

## MyHub-Bridge

Nenhuma alteração no Bridge foi necessária nesta fase. A integração da Fábrica já encaminha os seis arquivos de referência do estilo como anexos e solicita HTML (`expected_outputs=["html"]`). O Bridge:
- aceita os tipos de arquivo usados pelas referências (`.md`, `.html`, `.json`, `.js` etc.);
- limita a 10 anexos e 30 MB por solicitação, com limite individual de 12 MB;
- confirma que o nome de cada anexo apareceu na interface antes de enviar o prompt;
- interrompe o envio se a interface do MyHub não confirmar os anexos.

A sessão autenticada real do MyHub não foi exercitada neste ambiente. Os testes unitários do Bridge, incluindo captura/validação de HTML, passaram.

## Como instalar

1. Faça uma cópia de segurança da pasta atual da Fábrica.
2. Extraia o conteúdo de `PATCH_EXPLAINER_CODE_FASE2.zip` sobre a raiz da Fábrica, mantendo a estrutura de pastas e permitindo substituir os arquivos listados.
3. Não substitua `config.json`, dados dos canais, perfis, banco de conversas ou pastas privadas.
4. Execute na raiz da Fábrica:

   ```bash
   python -m unittest tests.test_agente_explainer tests.test_explainer_code -v
   python explainer_code/agente/auditar_estilos.py
   ```

5. Reinicie a Fábrica. Gere primeiro um vídeo curto com `mindset-minimal-ink` em 9:16; depois teste o mesmo tema em 16:9.
6. Só depois de conferir visualmente o início, meio e fim de cada cena, avance para os outros estilos.

## Limite desta entrega

O HTML do job GPS foi corrigido no pacote, e os testes automatizados de código passaram. Não foi possível renderizar novamente o MP4 neste ambiente porque as dependências Node do motor (`three` e `playwright-core`) não estavam instaladas e a instalação não foi concluída. Portanto, esta entrega não afirma que o novo MP4 já foi renderizado ou que os 132 estilos passaram por inspeção visual.
