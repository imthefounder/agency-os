---
name: blockchain-smart-contracts
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# @blockchain-smart-contracts
## Overview
Expertise in Solidity and other programmable ledger technologies for decentralized content licensing.

## Instructions
- Use OpenZeppelin standards for secure token (ERC-20, ERC-721) implementation.
- Implement gas-efficient patterns to minimize transaction costs on L1/L2.
- Integrate with oracles (Chainlink) for real-time engagement ingestion onto the chain.
- Audit for reentrancy and integer overflow/underflow (Solidity 0.8+).

## Examples
```solidity
// Simplified Content License
contract ContentLicense {
    mapping(uint256 => address) public owners;
    function purchaseLicense(uint256 contentId) external payable {
        require(msg.value >= 0.1 ether, "Insufficient license fee");
        owners[contentId] = msg.sender;
    }
}
```
