#include <stdio.h>
int isprime(int x);

int isprime(int x){
	int r=1,i=2;
	for(i=2;i<x;i++){
		if(x%i==0){
			r=0;
			break; 
		}
	}
	return r;
}

int main()
{
	int i=100,a=0,count=0;
	for(i=100;i<=200;i++){
		a=isprime(i);
		if(a==1){
			printf("%d\t",i);
			count++;
		}
		if(count%8==0){
			printf("\n");
		}
	}
	printf("\nThe number of prime is:%d",count);
	return 0;
}
