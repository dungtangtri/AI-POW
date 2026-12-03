package com.finhealth.airbac.repository;

import com.finhealth.airbac.entity.ClientTransactionEntity;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ClientTransactionRepository extends JpaRepository<ClientTransactionEntity, Long> {
}
