# Passo 4: o chat

```powershell
python lastrea\operations\step4_chat\start_chat.py           # só neste computador
python lastrea\operations\step4_chat\start_chat.py --rede    # também para celulares e computadores da mesma rede, sem internet
```

O chat é a tela do usuário comum: o Open WebUI, um programa aberto, ligado à API da Lastrea. Fica em
`http://127.0.0.1:3000`. **A primeira conta criada nele vira a do administrador** (a mesma que entra no painel).

**Este terminal fica aberto** enquanto o chat estiver no ar. Para fechar: Ctrl+C.

O passo:

1. Confere a chave do chat (passo 1) e a porta 3000 livre. Se a API (passo 3) não responder, só avisa: o chat
   abre, mas responde só depois que ela estiver no ar.
2. **Na primeira vez**, instala o Open WebUI num ambiente próprio, com o Python 3.12, em
   `%LOCALAPPDATA%\tcc-open-webui`. Leva alguns minutos, ocupa alguns GB e acontece uma vez só. O ambiente é
   separado porque o Open WebUI não roda no Python 3.13 do TCC e traz centenas de bibliotecas que brigariam com as
   do TCC.
3. Sobe o Open WebUI e avisa com "Chat no ar" quando ele responde. Na primeira vez, ele ainda prepara o banco: mais
   um ou dois minutos.

Na tela aparecem só os avisos e os erros do chat. Tudo o que ele escreve vai para `lastrea\data\chat.log`.

Como o chat é configurado (as quatro perguntas de exemplo, o aviso do escopo, o login com Google) está em
`lastrea\chat\README.md` e `lastrea\chat\open_webui.py`.

## Na rede local (`--rede`)

Com `--rede`, o chat escuta também no endereço do notebook na rede (por exemplo, `http://192.168.0.10:3000`), e
qualquer aparelho no mesmo roteador o abre pelo navegador. **Não precisa de internet**: um roteador sem internet, ou o
roteador do celular com os dados móveis desligados, basta. O passo mostra o endereço ao subir.

O que só você pode fazer, uma vez:

1. **Deixar o Windows aceitar a conexão** na porta 3000, só em rede privada. Num PowerShell aberto como
   administrador:
   `New-NetFirewallRule -DisplayName "Lastrea chat" -Direction Inbound -Protocol TCP -LocalPort 3000 -Profile Private -Action Allow`
   (para desfazer: `Remove-NetFirewallRule -DisplayName "Lastrea chat"`).
2. **Marcar a rede do Wi-Fi como privada**: Configurações > Rede e Internet > a rede > Tipo de perfil de rede.
3. **Criar as contas** de quem vai usar: no chat, Painel de administração > Usuários > +. Quem se cadastra sozinho
   fica pendente até você aprovar.

O que continua só neste computador: a API e o painel do administrador. Na rede eles passariam em HTTP, sem
criptografia, com a sua senha de administrador (doc 23, seção 3.3). Numa rede de faculdade, teste antes: muitas
isolam os aparelhos uns dos outros.

**Próximo:** o passo 5 (`lastrea\operations\step5_open`), num terminal novo.
