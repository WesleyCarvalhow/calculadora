import argparse
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlsplit


def somar(a: float, b: float) -> float:
    return a + b


def subtrair(a: float, b: float) -> float:
    return a - b


def multiplicar(a: float, b: float) -> float:
    return a * b


def dividir(a: float, b: float) -> float:
    if b == 0:
        raise ZeroDivisionError("Não é possível dividir por zero.")
    return a / b


def potencia(a: float, b: float) -> float:
    return a ** b


def resto(a: float, b: float) -> float:
    if b == 0:
        raise ZeroDivisionError("Não é possível calcular o resto com divisor zero.")
    return a % b


def raiz_quadrada(a: float) -> float:
    if a < 0:
        raise ValueError("Não existe raiz quadrada real de número negativo.")
    return math.sqrt(a)


# operação -> (nome, função, símbolo, quantidade de números)
OPERACOES = {
    "1": ("Adição", somar, "+", 2),
    "2": ("Subtração", subtrair, "-", 2),
    "3": ("Multiplicação", multiplicar, "*", 2),
    "4": ("Divisão", dividir, "/", 2),
    "5": ("Potência", potencia, "^", 2),
    "6": ("Resto da divisão", resto, "%", 2),
    "7": ("Raiz quadrada", raiz_quadrada, "√", 1),
}

OPERACOES_WEB = {
    "somar": "1",
    "subtrair": "2",
    "multiplicar": "3",
    "dividir": "4",
    "potencia": "5",
    "resto": "6",
    "raiz": "7",
}


def _validar_numero(valor: Any, campo: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"O campo '{campo}' deve ser um número.")
    try:
        numero = float(valor)
    except (OverflowError, ValueError):
        raise ValueError(f"O campo '{campo}' está fora do limite permitido.")
    if not math.isfinite(numero):
        raise ValueError(f"O campo '{campo}' deve ser um número finito.")
    return numero


def calcular(operacao: str, primeiro: Any, segundo: Any = None) -> float:
    """Valida e executa uma operação compartilhada pelo terminal e pela API."""
    if operacao not in OPERACOES_WEB:
        raise ValueError("Operação inválida.")

    chave = OPERACOES_WEB[operacao]
    nome, funcao, _, quantidade = OPERACOES[chave]
    numero1 = _validar_numero(primeiro, "primeiro")

    if quantidade == 1:
        if segundo is not None:
            raise ValueError(f"A operação '{nome}' aceita apenas um número.")
        argumentos = (numero1,)
    else:
        if segundo is None:
            raise ValueError(f"A operação '{nome}' precisa de dois números.")
        numero2 = _validar_numero(segundo, "segundo")
        argumentos = (numero1, numero2)

    try:
        resultado = funcao(*argumentos)
    except OverflowError:
        raise ValueError("O resultado está fora do limite permitido.")

    if not math.isfinite(resultado):
        raise ValueError("O resultado está fora do limite permitido.")
    return resultado


def formatar_numero(numero: float) -> str:
    return f"{numero:g}"


def ler_numero(mensagem: str) -> float:
    """Pede um número até o usuário digitar um valor válido."""
    while True:
        texto = input(mensagem).strip().replace(",", ".")
        try:
            numero = float(texto)
            if not math.isfinite(numero):
                raise ValueError
            return numero
        except ValueError:
            print("Valor inválido! Digite um número finito (ex: 10 ou 3,5).")


def mostrar_menu() -> None:
    print("\n=== CALCULADORA ===")
    for chave, (nome, _, _, _) in OPERACOES.items():
        print(f"{chave} - {nome}")
    print("8 - Ver histórico")
    print("9 - Limpar histórico")
    print("0 - Sair")


def mostrar_historico(historico: List[str]) -> None:
    if not historico:
        print("\nHistórico vazio.")
        return
    print("\n--- Histórico ---")
    for indice, item in enumerate(historico, start=1):
        print(f"{indice}. {item}")


def executar_terminal() -> None:
    historico = []

    while True:
        mostrar_menu()
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "0":
            print("Até mais!")
            break
        if opcao == "8":
            mostrar_historico(historico)
            continue
        if opcao == "9":
            historico.clear()
            print("Histórico limpo.")
            continue
        if opcao not in OPERACOES:
            print("Opção inválida!")
            continue

        _, _, simbolo, quantidade = OPERACOES[opcao]
        try:
            primeiro = ler_numero("Digite o número: ") if quantidade == 1 else ler_numero(
                "Digite o primeiro número: "
            )
            segundo = None if quantidade == 1 else ler_numero("Digite o segundo número: ")
            operacao = next(
                chave_web for chave_web, chave_terminal in OPERACOES_WEB.items()
                if chave_terminal == opcao
            )
            resultado = calcular(operacao, primeiro, segundo)
        except (ValueError, ZeroDivisionError) as erro:
            print(f"Erro: {erro}")
            continue

        if quantidade == 1:
            expressao = f"{simbolo}{formatar_numero(primeiro)} = {formatar_numero(resultado)}"
        else:
            expressao = (
                f"{formatar_numero(primeiro)} {simbolo} {formatar_numero(segundo)} "
                f"= {formatar_numero(resultado)}"
            )
        print(f"Resultado: {formatar_numero(resultado)}")
        historico.append(expressao)


class CalculadoraHandler(BaseHTTPRequestHandler):
    def _responder_json(self, status: int, dados: Dict[str, Any]) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self) -> None:
        if urlsplit(self.path).path not in ("/", "/index.html"):
            self._responder_json(404, {"erro": "Página não encontrada."})
            return

        pagina = Path(__file__).with_name("index.html")
        corpo = pagina.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/api/calcular":
            self._responder_json(404, {"erro": "Endpoint não encontrado."})
            return

        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._responder_json(400, {"erro": "Tamanho da requisição inválido."})
            return
        if tamanho <= 0 or tamanho > 10_000:
            self._responder_json(400, {"erro": "Tamanho da requisição inválido."})
            return

        try:
            dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
            if not isinstance(dados, dict):
                raise ValueError("O corpo da requisição deve ser um objeto JSON.")
            operacao = dados.get("operacao")
            primeiro = dados.get("primeiro")
            segundo = dados.get("segundo")
            if not isinstance(operacao, str):
                raise ValueError("Informe uma operação válida.")
            resultado = calcular(operacao, primeiro, segundo)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._responder_json(400, {"erro": "O corpo da requisição não contém JSON válido."})
            return
        except (ValueError, ZeroDivisionError) as erro:
            self._responder_json(400, {"erro": str(erro)})
            return

        self._responder_json(200, {"resultado": resultado})

    def log_message(self, formato: str, *argumentos: Any) -> None:
        print(f"[web] {self.address_string()} - {formato % argumentos}")


def executar_servidor(host: str, porta: int) -> None:
    servidor = ThreadingHTTPServer((host, porta), CalculadoraHandler)
    print(f"Calculadora disponível em http://{host}:{porta}")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    finally:
        servidor.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Calculadora com terminal e interface web.")
    parser.add_argument("--web", action="store_true", help="Inicia a interface web.")
    parser.add_argument("--host", default="127.0.0.1", help="Endereço do servidor web.")
    parser.add_argument("--port", type=int, default=8000, help="Porta do servidor web.")
    argumentos = parser.parse_args()

    if not 1 <= argumentos.port <= 65535:
        parser.error("A porta deve estar entre 1 e 65535.")

    if argumentos.web:
        executar_servidor(argumentos.host, argumentos.port)
    else:
        executar_terminal()


if __name__ == "__main__":
    main()
