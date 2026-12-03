package com.finhealth.airbac.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;

@Entity
@Table(name = "client_transactions")
public class ClientTransactionEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "tx_code", nullable = false, unique = true, length = 32)
    private String txCode;

    @Column(name = "client_name", nullable = false, length = 128)
    private String clientName;

    @Column(name = "amount_usd", nullable = false, precision = 14, scale = 2)
    private BigDecimal amountUsd;

    @Column(name = "account_masked", nullable = false, length = 64)
    private String accountMasked;

    @Column(nullable = false, length = 64)
    private String region;

    public ClientTransactionEntity() {}

    public ClientTransactionEntity(String txCode, String clientName, BigDecimal amountUsd, String accountMasked, String region) {
        this.txCode = txCode;
        this.clientName = clientName;
        this.amountUsd = amountUsd;
        this.accountMasked = accountMasked;
        this.region = region;
    }

    public Long getId() { return id; }
    public String getTxCode() { return txCode; }
    public String getClientName() { return clientName; }
    public BigDecimal getAmountUsd() { return amountUsd; }
    public String getAccountMasked() { return accountMasked; }
    public String getRegion() { return region; }
}
