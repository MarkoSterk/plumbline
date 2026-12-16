import codecs
import re
import shlex
from typing import ClassVar
from urllib.parse import unquote_plus

from app.exceptions.invalid_import import InvalidImport
from app.schemas.draft import (
    AuthConfig,
    AuthType,
    BodyConfig,
    BodyMode,
    FormField,
    KeyValue,
    RequestDraft,
    RequestOptions,
)

from .url_text import UrlText


class CurlCommand:
    """Reads a cURL command, such as one copied from browser developer tools."""

    _ANSI_QUOTED = re.compile(r"\$'((?:[^'\\]|\\.)*)'", re.DOTALL)
    _SHORT_WITH_VALUE = "XHdFubAeoTmxcwCDEKPQrtUyYz"
    _CMD = re.compile(r"\s\^(?:\"|\r?\n)")
    _LONG_WITH_VALUE: ClassVar[dict[str, str]] = {
        "--request": "X",
        "--header": "H",
        "--data": "d",
        "--data-raw": "raw",
        "--data-ascii": "d",
        "--data-binary": "d",
        "--data-urlencode": "encode",
        "--json": "json",
        "--form": "F",
        "--form-string": "form-string",
        "--user": "u",
        "--cookie": "b",
        "--user-agent": "A",
        "--referer": "e",
        "--url": "url",
        "--max-time": "m",
        "--output": "o",
        "--upload-file": "T",
        "--proxy": "x",
        "--connect-timeout": "",
        "--cookie-jar": "c",
        "--write-out": "w",
        "--cert": "",
        "--key": "",
        "--cacert": "",
        "--retry": "",
        "--resolve": "",
        "--range": "r",
        "--oauth2-bearer": "bearer",
    }
    #: Options whose value must not be taken for the URL, but has no use here.
    _IGNORED_WITH_VALUE = frozenset(
        """
        --abstract-unix-socket --alt-svc --aws-sigv4 --capath --cert-type
        --ciphers --config --connect-to --continue-at --create-file-mode
        --crlfile --curves --delegation --dns-interface --dns-ipv4-addr
        --dns-ipv6-addr --dns-servers --doh-url --dump-header --ech --egd-file
        --engine --etag-compare --etag-save --expect100-timeout --ftp-account
        --ftp-alternative-to-user --ftp-method --ftp-port --ftp-ssl-ccc-mode
        --happy-eyeballs-timeout-ms --haproxy-clientip --hostpubmd5
        --hostpubsha256 --hsts --interface --ip-tos --ipfs-gateway
        --keepalive-cnt --keepalive-time --key-type --knownhosts --krb
        --libcurl --limit-rate --local-port --login-options --mail-auth
        --mail-from --mail-rcpt --max-filesize --max-redirs --netrc-file
        --noproxy --output-dir --parallel-max --parallel-max-host --pass
        --pinnedpubkey --preproxy --proto --proto-default --proto-redir
        --proxy-cacert --proxy-capath --proxy-cert --proxy-cert-type
        --proxy-ciphers --proxy-crlfile --proxy-header --proxy-key
        --proxy-key-type --proxy-pass --proxy-pinnedpubkey
        --proxy-service-name --proxy-tls13-ciphers --proxy-tlsauthtype
        --proxy-tlspassword --proxy-tlsuser --proxy-user --proxy1.0 --pubkey
        --quote --random-file --rate --request-target --retry-delay
        --retry-max-time --sasl-authzid --service-name --sigalgs --socks4
        --socks4a --socks5 --socks5-gssapi-service --socks5-hostname
        --speed-limit --speed-time --ssl-sessions --stderr --telnet-option
        --tftp-blksize --time-cond --tls-max --tls13-ciphers --tlsauthtype
        --tlspassword --tlsuser --trace --trace-ascii --trace-config
        --unix-socket --upload-flags --url-query --variable --vlan-priority
        """.split()
    )

    @staticmethod
    def looks_like(text: str) -> bool:
        return re.match(r"\s*(\$\s*)?curl(\.exe)?\s", text) is not None

    @staticmethod
    def from_cmd(text: str) -> str:
        """Takes away the ``^`` escapes of the Windows command prompt."""
        found: list[str] = []
        quoted = False
        position = 0
        while position < len(text):
            char = text[position]
            position += 1
            if char == "^" and not quoted:
                # An escaped line end joins the lines; what follows is literal.
                position += len(re.match(r"(\r?\n)?", text[position:]).group())
                found.append(text[position : position + 1])
                position += 1
                continue
            if char == '"':
                quoted = not quoted
            found.append(char)
        return "".join(found)

    @staticmethod
    def words(text: str) -> list[str]:
        if CurlCommand._CMD.search(text) and not re.search(r"\\\r?\n", text):
            try:
                return shlex.split(CurlCommand.from_cmd(text.strip()))
            except ValueError as error:
                raise InvalidImport(
                    f"The cURL command cannot be read: {error}"
                ) from None
        text = re.sub(r"\\\r?\n", " ", text.strip().removeprefix("$ "))

        def unescape(match: re.Match[str]) -> str:
            raw = match.group(1)
            # unicode_escape reads Latin-1, so escape other characters first.
            ascii_text = raw.encode("ascii", "backslashreplace").decode("ascii")
            value = codecs.decode(ascii_text.replace(r"\'", "'"), "unicode_escape")
            return shlex.quote(value)

        try:
            return shlex.split(CurlCommand._ANSI_QUOTED.sub(unescape, text))
        except (ValueError, UnicodeDecodeError) as error:
            raise InvalidImport(f"The cURL command cannot be read: {error}") from None

    @staticmethod
    def options(words: list[str]) -> list[tuple[str, str]]:
        """Pairs of option and value; plain arguments have the option ``url``."""
        found: list[tuple[str, str]] = []
        rest = iter(words)
        for word in rest:
            if word.startswith("--"):
                name, has_value, value = word.partition("=")
                if name in CurlCommand._LONG_WITH_VALUE:
                    value = value if has_value else next(rest, "")
                    found.append((CurlCommand._LONG_WITH_VALUE[name], value))
                elif name in CurlCommand._IGNORED_WITH_VALUE:
                    if not has_value:
                        next(rest, "")
                else:
                    found.append((word, ""))
            elif word.startswith("-") and len(word) > 1:
                letters = word[1:]
                while letters:
                    letter, letters = letters[0], letters[1:]
                    if letter in CurlCommand._SHORT_WITH_VALUE:
                        found.append((letter, letters or next(rest, "")))
                        break
                    found.append((letter, ""))
            else:
                found.append(("url", word))
        return found

    @staticmethod
    def parse(text: str) -> tuple[RequestDraft, list[str]]:
        """The request and notes about what could not be taken over."""
        method = url = ""
        as_query = False
        headers: list[KeyValue] = []
        data: list[str] = []
        form: list[FormField] = []
        auth = AuthConfig(type=AuthType.NONE)
        options = RequestOptions(follow_redirects=False)
        warnings: list[str] = []

        for option, value in CurlCommand.options(CurlCommand.words(text)[1:]):
            match option:
                case "url":
                    url = url or value
                case "X":
                    method = value
                case "I" | "--head":
                    method = method or "HEAD"
                case "G" | "--get":
                    as_query = True
                case "H":
                    name, _, content = value.partition(":")
                    name = name.removesuffix(";").strip()
                    headers.append(KeyValue(key=name, value=content.strip()))
                case "A":
                    headers.append(KeyValue(key="User-Agent", value=value))
                case "e":
                    headers.append(KeyValue(key="Referer", value=value))
                case "b":
                    if "=" in value:
                        headers.append(KeyValue(key="Cookie", value=value))
                    else:
                        warnings.append(f"The cookie file {value} was left out.")
                case "d" if value.startswith("@"):
                    warnings.append(f"The body file {value[1:]} was left out.")
                case "d" | "raw":
                    data.append(value)
                case "json":
                    data.append(value)
                    headers.append(
                        KeyValue(key="Content-Type", value="application/json")
                    )
                    headers.append(KeyValue(key="Accept", value="application/json"))
                case "encode":
                    name, equals, content = value.partition("=")
                    if not equals:
                        name, content = "", name
                    encoded = UrlText.encode(UrlText.literal(content))
                    data.append(f"{name}={encoded}" if name else encoded)
                case "F" | "form-string":
                    name, _, content = value.partition("=")
                    is_file = option == "F" and content.startswith(("@", "<"))
                    if is_file:
                        warnings.append(
                            f"Attach the file for the form field {name!r} again."
                        )
                        content = ""
                    form.append(FormField(key=name, value=content, is_file=is_file))
                case "u":
                    username, _, password = value.partition(":")
                    auth = AuthConfig(
                        type=AuthType.BASIC, username=username, password=password
                    )
                case "bearer":
                    auth = AuthConfig(type=AuthType.BEARER, token=value)
                case "r":
                    headers.append(KeyValue(key="Range", value=f"bytes={value}"))
                case "T":
                    warnings.append(f"The body file {value} was left out.")
                case "k" | "--insecure":
                    options.verify_tls = False
                case "L" | "--location":
                    options.follow_redirects = True
                case "m":
                    try:
                        options.timeout_seconds = min(max(float(value), 0), 3600)
                    except ValueError:
                        pass

        if not url:
            raise InvalidImport("The cURL command has no URL.")
        base, params = UrlText.split(url)
        body = BodyConfig()
        joined = "&".join(data)
        if as_query:
            params += UrlText.split(f"?{joined}")[1] if joined else []
        elif form:
            body = BodyConfig(mode=BodyMode.FORM_DATA, form_data=form)
        elif data:
            body = CurlCommand.body(joined, headers)
        has_body = body.mode is not BodyMode.NONE
        draft = RequestDraft(
            method=(method or ("POST" if has_body else "GET")).upper(),
            url=base,
            params=params,
            headers=headers,
            auth=auth,
            body=body,
            options=options,
        )
        return draft, warnings

    @staticmethod
    def body(text: str, headers: list[KeyValue]) -> BodyConfig:
        content_type = next(
            (row.value for row in headers if row.key.lower() == "content-type"), ""
        )
        if "json" in content_type:
            return BodyConfig(mode=BodyMode.JSON, json_text=text)
        if content_type and "x-www-form-urlencoded" not in content_type:
            return BodyConfig(
                mode=BodyMode.TEXT, text=text, text_type=content_type.split(";")[0]
            )
        if not content_type and text.lstrip().startswith(("{", "[")):
            # cURL would call this a form, which is rarely what was meant.
            return BodyConfig(mode=BodyMode.JSON, json_text=text)
        rows = []
        for pair in text.split("&"):
            key, _, value = pair.partition("=")
            rows.append(KeyValue(key=unquote_plus(key), value=unquote_plus(value)))
        return BodyConfig(mode=BodyMode.URLENCODED, urlencoded=rows)
