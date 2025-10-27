from web3 import Web3
from web3.providers.rpc import HTTPProvider
import requests
import json

bayc_address = "0xBC4CA0EdA7647A8aB7C2061c2E118A18a936f13D"
contract_address = Web3.to_checksum_address(bayc_address)

# You will need the ABI to connect to the contract
# The file 'abi.json' has the ABI for the bored ape contract
# In general, you can get contract ABIs from etherscan
# https://api.etherscan.io/api?module=contract&action=getabi&address=0xBC4CA0EdA7647A8aB7C2061c2E118A18a936f13D
with open('ape_abi.json', 'r') as f:
    abi = json.load(f)

############################
# Connect to an Ethereum node
api_url = "https://mainnet.infura.io/v3/aeb66997503f4dbba46cbbcf230edfc6"  # YOU WILL NEED TO PROVIDE THE URL OF AN ETHEREUM NODE
provider = HTTPProvider(api_url)
web3 = Web3(provider)

def _ipfs_to_gateway_url(ipfs_uri: str, gateway: str = "pinata") -> str:
    """
    Convert an ipfs://CID/path URI to an HTTP gateway URL for fetching JSON.
    Default gateway is Pinata; 'ipfsio' uses the public ipfs.io gateway.
    If the input is already an http(s) URL, return it unchanged.
    """
    if not isinstance(ipfs_uri, str):
        raise ValueError("tokenURI must be a string")
    if ipfs_uri.startswith("ipfs://"):
        path = ipfs_uri[len("ipfs://"):]
        if gateway == "pinata":
            return f"https://gateway.pinata.cloud/ipfs/{path}"
        elif gateway == "ipfsio":
            return f"https://ipfs.io/ipfs/{path}"
    return ipfs_uri  # already http(s)

def _fetch_json_from_ipfs(token_uri: str) -> dict:
    """
    Fetch metadata JSON from IPFS.
    Try Pinata first; if it fails (network/ratelimit), fall back to ipfs.io.
    """
    try:
        url = _ipfs_to_gateway_url(token_uri, "pinata")
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        return r.json()
    except Exception:
        url = _ipfs_to_gateway_url(token_uri, "ipfsio")
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        return r.json()

def _extract_eyes(attributes) -> str:
    """
    From the attributes array, find the item with trait_type == 'Eyes'
    and return its 'value'. Return empty string if not found.
    """
    if isinstance(attributes, list):
        for item in attributes:
            try:
                if str(item.get("trait_type", "")).lower() == "eyes":
                    return str(item.get("value", ""))
            except Exception:
                continue
    return ""

def get_ape_info(ape_id):
    assert isinstance(ape_id, int), f"{ape_id} is not an int"
    assert 0 <= ape_id, f"{ape_id} must be at least 0"
    assert 9999 >= ape_id, f"{ape_id} must be less than 10,000"

    data = {'owner': "", 'image': "", 'eyes': ""}

    # YOUR CODE HERE
        # 1) Build the contract object
    contract = web3.eth.contract(address=contract_address, abi=abi)

    # 2) Read owner and tokenURI from chain
    owner = contract.functions.ownerOf(ape_id).call()
    token_uri = contract.functions.tokenURI(ape_id).call()

    # 3) Fetch metadata JSON from IPFS, then extract image and Eyes trait
    meta = _fetch_json_from_ipfs(token_uri)
    image_uri = meta.get("image", "") or meta.get("image_url", "")
    eyes = _extract_eyes(meta.get("attributes", []))

    # 4) Assemble the return value
    #    - owner in checksum format
    #    - image returned as-is (usually ipfs://...)
    data['owner'] = Web3.to_checksum_address(owner)
    data['image'] = image_uri
    data['eyes'] = eyes

    assert isinstance(data, dict), f'get_ape_info{ape_id} should return a dict'
    assert all([a in data.keys() for a in
                ['owner', 'image', 'eyes']]), f"return value should include the keys 'owner','image' and 'eyes'"
    return data
